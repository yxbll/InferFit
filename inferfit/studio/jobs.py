"""Use a separate CLI process. The Windows one-file app re-enters as a worker."""
from datetime import datetime
import os
from pathlib import Path
import subprocess
import threading
import sys
import zipfile

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox,QPlainTextEdit,QWidget

from .. import remote,profile
from . import custom_job
from .design import Spin, Combo
from .design import frame,button,label,row,select,field,notice
from .pages import Page
from .dialogs import error_text
from ..i18n import LANG

LOCAL=("quick","full","custom","scan","copy")
REMOTE=("quick","full","custom","memory","cpu","tune","experts")


def plan(server,mode,port,model,preview,out):
    if mode=="custom" or mode not in (REMOTE if server else LOCAL):
        raise ValueError("Unknown task")
    benchmark=mode in ("quick","full")
    if server:
        task="auto" if benchmark else mode
        args=["remote",task,"--profile",server["path"]]
        ssh,_=remote.command(server["path"],task,mode=="quick")
        if ssh[-2]!=server["destination"] or profile.load(server["path"])["hostname"]!=server["hostname"]:
            raise ValueError("SSH target changed. Re-import this profile.")
        if mode=="quick":
            args.append("--quick")
    else:
        args=["local","auto" if benchmark else "memory" if mode=="copy" else "scan"]
        if benchmark:
            args+=["--"+mode,"--port",str(port)]
            if model.strip():
                args+=["--model",model.strip()]
        if not preview:
            args.append("--run")
    if preview:
        args.append("--dry-run")
    else:
        args+=["--out",str(out)]
    return args


class PasswordJob:
    """Keep credentials in the desktop's memory. Do not pass them to subprocesses."""
    def __init__(self,path,login,mode,quick,out,logfile,lang):
        self.code=None
        self.failure=None
        prepared=remote.prepare(path,mode,quick)
        log=logfile.open("xb")
        def run():
            token=LANG.set(lang)
            def write(message):
                log.write(message)
                log.flush()
            status=2
            try:
                write(("SSH · "+login.endpoint.display+"\n").encode())
                status,archive=remote.password_task(prepared,login,mode,out,write)
                write((str(archive)+"\n").encode("utf-8"))
            except Exception as exc:
                self.failure=str(exc) if isinstance(exc,ValueError) else type(exc).__name__
                write((error_text(lambda zh,en: zh if lang=="zh-CN" else en, self.failure)+"\n").encode("utf-8"))
            finally:
                LANG.reset(token)
                log.close()
                self.code=status
        threading.Thread(target=run,daemon=True).start()

    def poll(self):
        return self.code


def launch(root,job,args,lang):
    logfile=root/"logs"/(job+".log")
    logfile.parent.mkdir(parents=True,exist_ok=True)
    argv=["--lang",lang,*args]
    if getattr(sys,"frozen",False):
        cmd=[sys.executable,"--_job",str(logfile),*argv]
        proc=subprocess.Popen(cmd,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    else:
        app=Path(sys.argv[0]).resolve()
        entry=[str(app)] if zipfile.is_zipfile(app) else ["-m","inferfit"]
        with logfile.open("xb") as stream:
            proc=subprocess.Popen([sys.executable,"-X","utf8","-u",*entry,*argv],
                                 stdout=stream,stderr=subprocess.STDOUT,
                                 creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    return proc,logfile


def open_folder(folder):
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder.resolve())))


class Jobs(Page):
    def __init__(self,win):
        super().__init__(win)
        t=self.t
        self.heading(t("性能测试","Benchmarks"),button(t("历史结果","Results"),self.history,symbol="folder"))
        self.note(t("测试独立运行。请先核对目标，同一时间只运行一个任务。",
                    "Verify the selected target before starting. Run one job at a time."))
        self.server=win.host()
        choices={"quick":t("快速推理 · 2K / 4K","Quick inference · 2K / 4K"),
                 "custom":t("自定义推理","Custom inference"),
                 "full":t("完整推理 · 至 32K","Full inference · up to 32K"),
                 "scan":t("只读设备清单","Device inventory"),"copy":t("单线程内存复制","Memory copy"),
                 "memory":t("多线程内存带宽","Memory bandwidth"),"cpu":t("纯 CPU 推理","CPU-only GGUF"),
                 "tune":t("Strata 专家线程扫描","Strata thread sweep"),"experts":t("Strata 专家调度","Strata expert placement")}
        panel,b=frame()
        self.mode=select([(choices[m],m) for m in (REMOTE if self.server else LOCAL)])
        b.addLayout(field(t("任务","Task"),self.mode))
        self.port=Spin();self.port.setRange(1,65535)
        self.port.setValue(win.bench_port)
        self.model=Combo()
        self.model.setEditable(True)
        self.model.setMinimumContentsLength(16)
        self.model.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.model.setPlaceholderText(t("服务只有一个模型时可留空","Optional with a single model"))
        self.connection=QWidget()
        if not self.server:
            self.models()
            self.port.valueChanged.connect(self.models)
        else:
            b.addWidget(label(self.server["destination"]+"   /   "+self.server["hostname"],"caption"))
            try:
                target=profile.load(self.server["path"])
                self.port.setValue(target["port"])
                self.model.setEditText(target["model"])
            except (OSError,ValueError):
                pass
        title=t("远端端口","Remote port") if self.server else t("本机端口","Local port")
        self.connection.setLayout(row(label(title,"caption"),self.port,
                label(t("模型 ID","Model ID"),"caption"),(self.model,1)))
        b.addWidget(self.connection)
        self.settings=custom_job.Settings(win)
        b.addWidget(self.settings)
        self.settings.kind.currentIndexChanged.connect(self.refresh)
        self.tip=label("","caption",True)
        b.addWidget(self.tip)
        self.box.addWidget(panel)
        panel,b=frame()
        self.status=label("","section")
        self.preview=button(t("仅预检","Preview"),lambda:self.begin(True))
        self.go_btn=button(t("开始测试","Start test"),lambda:self.begin(False),"primary","play")
        b.addLayout(row(self.status,None,self.preview,self.go_btn))
        self.log=QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setStyleSheet("font-family:'Cascadia Mono','Microsoft YaHei UI';font-size:13px;")
        self.log.setPlaceholderText(t("任务输出会显示在此处。","Job output will appear here."))
        b.addWidget(self.log,1)
        self.box.addWidget(panel,1)
        self.mode.currentIndexChanged.connect(self.refresh)
        cached=win.custom_settings[win.uid]
        if cached.get("active"):
            self.mode.setCurrentIndex(self.mode.findData("custom"))
            if "port" in cached:
                self.port.setValue(cached["port"])
                self.model.setEditText(cached["model"])
        self.port.valueChanged.connect(self.remember_endpoint)
        self.model.currentTextChanged.connect(self.remember_endpoint)
        self.refresh()

    def remember_endpoint(self,*_):
        if self.mode.currentData()=="custom":
            self.win.custom_settings[self.win.uid].update(port=self.port.value(),model=self.model.currentText())

    def history(self):
        path=self.store.root/"results"
        path.mkdir(exist_ok=True)
        open_folder(path)

    def models(self,*args):
        self.win.bench_port=self.port.value()
        self.model.clear()
        self.model.addItem("")
        for s in self.win.catalog.get("services",[]):
            if s["protocol"]=="openai" and f":{self.port.value()}/" in s["url"]:
                self.model.addItems(s["models"])
        if self.model.count()==2:
            self.model.setCurrentIndex(1)

    def refresh(self,*_):
        w=self.win
        t=self.t
        m=self.mode.currentData()
        busy=w.job is not None
        self.preview.setEnabled(not busy)
        self.go_btn.setEnabled(not busy)
        self.mode.setEnabled(not busy)
        self.connection.setVisible(not self.server or m=="custom")
        self.settings.setVisible(m=="custom")
        w.custom_settings[w.uid]["active"]=m=="custom"
        self.settings.setEnabled(not busy)
        for ctl in (self.port,self.model):
            ctl.setEnabled(not busy and (m=="custom" or not self.server and m in ("quick","full")))
        if m in ("tune","experts"):
            msg=t("会多次重启选定的 Strata 服务，须有维护窗口。任务结束后请核对恢复状态。",
                  "Repeated Strata restarts. Reserve downtime and check restoration after the sweep.")
        elif m=="custom":
            if self.settings.kind.currentData()=="prompt":
                msg=t("按实际输入和输出计时，正常提前结束也计入。原文会发送给所选目标。",
                      "The selected target receives the exact prompt. Normal early stops count.")
            else:
                msg=t("输入长度以 token 为单位，多个档位用逗号分隔。预热和校准不计入正式轮次。",
                      "Enter token counts separated by commas. Warmup and calibration are excluded.")
        elif m in ("quick","full"):
            msg=t("发送真实的单并发推理请求。接口需支持流式聊天和 token 计数。",
                  "Sends real, sequential requests. Requires streaming chat and token counts.")
        elif m=="copy":
            msg=t("会在此电脑占用约 128 MiB，复制 64 MiB 缓冲区。","Copies a 64 MiB buffer locally using about 128 MiB of RAM.")
        elif m=="scan":
            msg=t("只读取本机的设备配置，不运行性能测试。","Reads this computer's inventory without running a benchmark.")
        else:
            msg=t("将占用远端 CPU 或内存带宽，请避开其他高负载任务。",
                  "Uses CPU or memory bandwidth on the remote host. Avoid other heavy jobs.")
        self.tip.setText(msg)
        self.status.setText(t("运行中","Running") if busy else t("任务日志","Job log"))
        if self.log.toPlainText()!=w.output.rstrip():
            self.log.setPlainText(w.output.rstrip())
            bar=self.log.verticalScrollBar()
            bar.setValue(bar.maximum())

    def begin(self,preview):
        if self.win.job is not None:
            return
        tag=datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        folder=self.store.root/"results"/tag
        mode=self.mode.currentData()
        try:
            if mode=="custom":
                settings,prepared=custom_job.prepare(self.server,self.settings.settings(),
                                                     self.port.value(),self.model.currentText())
                destination=self.win.target.currentText()
                if self.server:
                    destination+=" · "+self.server["destination"]
                details=(destination+f" · 127.0.0.1:{settings['port']}\n"+
                    (settings.get("model") or self.t("使用默认模型","Default model"))+"\n"+
                    custom_job.describe(settings,self.win.lang)+"\n"+self.tip.text())
                if preview:
                    self.win.output=self.t("仅预检，未发出请求。","Preview only. No requests sent.")+"\n"+details
                    self.refresh()
                    return
                if not self.confirm(details):
                    return
                login=None
                if self.server:
                    ok,login=self.win.credentials(self.server)
                    if not ok:
                        return
                worker=custom_job.CustomJob(self.store.root,tag,settings,prepared,login,folder,self.win.lang)
                self.win.job=(worker,worker.path)
                self.win.output=""
                self.win.badges()
                self.refresh()
                return
            args=plan(self.server,mode,self.port.value(),self.model.currentText(),preview,folder)
            if not preview:
                destination=self.win.target.currentText()
                if self.server:
                    destination+=" · "+self.server["destination"]
                if not self.confirm(destination+"\n"+self.mode.currentText()+"\n\n"+self.tip.text()):
                    return
            login=None
            if self.server and not preview:
                ok,login=self.win.credentials(self.server)
                if not ok:
                    return
            if login:
                logfile=self.store.root/"logs"/(tag+".log")
                logfile.parent.mkdir(parents=True,exist_ok=True)
                worker=PasswordJob(self.server["path"],login,args[1],mode=="quick",
                                   folder,logfile,self.win.lang)
                self.win.job=(worker,logfile)
            else:
                self.win.job=launch(self.store.root,tag,args,self.win.lang)
            self.win.output=""
            self.win.badges()
            self.refresh()
        except (OSError,ValueError) as exc:
            self.error(exc)
