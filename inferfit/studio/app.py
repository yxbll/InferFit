"""Desktop shell. Starts idle and never connects, samples, or benchmarks at startup."""
import argparse
from datetime import datetime
import os
from pathlib import Path
import platform
import queue
import sys
import threading
import time
from PySide6.QtCore import Qt,QTimer,QSize,QLockFile,QLocale
from PySide6.QtGui import QFont,QPalette,QColor
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QHBoxLayout,QVBoxLayout,
                               QScrollArea,QSizePolicy,QComboBox,QFrame,QMessageBox)
from shiboken6 import isValid

from .. import __version__,bridge,observer,remote,profile,password_ssh
from ..i18n import LANG
from .store import Store
from .design import STYLE,MUTED,MINT,frame,row,label,icon,button,select,notice
from .dashboard import Dashboard
from .dialogs import error_text
from .jobs import Jobs
from .pages import Servers,Providers,Library,Api

PAGES={
    "monitor":("实时监控","Monitor",Dashboard),
    "test":("性能测试","Benchmarks",Jobs),
    "server":("服务器","Servers",Servers),
    "models":("模型库","Models",Library),
    "providers":("模型提供商","Providers",Providers),
    "api":("本地 API","Local API",Api),
}
def application():
    QLocale.setDefault(QLocale.c())
    app=QApplication.instance() or QApplication(["InferFit"])
    app.setApplicationName("InferFit")
    app.setApplicationVersion(__version__)
    app.setStyle("Fusion")
    palette=app.palette()
    for attr,code in ((QPalette.Window,"#0e121a"),(QPalette.Base,"#101722"),
                      (QPalette.WindowText,"#e6edf7"),(QPalette.ButtonText,"#e6edf7"),
                      (QPalette.Button,"#202b39"),(QPalette.Text,"#e6edf7"),
                      (QPalette.PlaceholderText,"#8292a7"),(QPalette.Highlight,"#20705c")):
        palette.setColor(attr,QColor(code))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)
    app.setWindowIcon(icon("logo",size=64))
    return app


class Studio(QMainWindow):
    def __init__(self,store,language=None,initial_profile=None):
        super().__init__()
        self.store=store
        self.lang=language or store.doc["lang"]
        self.uid=store.doc["active"]
        if initial_profile:
            self.uid=store.link(initial_profile)
            store.update(active=self.uid)
        if not any(s["id"]==self.uid for s in store.doc["servers"]):
            self.uid="local"
        self.catalog={}
        self.scanning=False
        self.monitor_thread=None
        self.timeline=observer.Timeline()
        self.timeline.reset(self.uid)
        self.last_clip_token=None
        self.bridge=bridge.Bridge(store,self.timeline,lambda:self.catalog)
        self.events=queue.Queue()
        self.monitoring=False
        self.stop_event=None
        self.tag=0
        self.bench_port=8080
        self.custom_settings={}
        self.page_id="monitor"
        self.job=None
        self.output=""
        self.setWindowTitle("InferFit Studio  ·  "+__version__+" Beta")
        screen=self.screen().availableGeometry()
        self.setMinimumSize(min(920,screen.width()-30),min(610,screen.height()-70))
        self.resize(min(1230,screen.width()-40),min(825,screen.height()-86))
        self.build()
        self.poll=QTimer(self)
        self.poll.timeout.connect(self.tick)
        self.poll.start(160)

    def t(self,zh,en):
        return en if self.lang=="en" else zh

    def build(self):
        t=self.t
        old=self.takeCentralWidget()
        if old:
            old.deleteLater()
        root=QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        layout=QHBoxLayout(root)
        layout.setContentsMargins(0,0,0,0);layout.setSpacing(0)
        rail,b=frame("rail",gap=6,pad=14)
        rail.setFixedWidth(205)
        self.rail=rail
        self.collapsible=[]
        logo=label()
        logo.setPixmap(icon("logo",size=37).pixmap(37,37))
        b.addSpacing(7)
        brand=label("InferFit","brand")
        self.collapsible.append(brand)
        b.addLayout(row(logo,brand,None))
        b.addSpacing(25)
        self.nav={}
        for key,(cn,en,_) in PAGES.items():
            if key in ("monitor","models"):
                cap=label(t("工作台","WORKSPACE") if key=="monitor" else t("模型与接口","MODELS & API"),"overline")
                self.collapsible.append(cap)
                b.addWidget(cap)
                b.addSpacing(3)
            item=button("  "+t(cn,en),lambda k=key:self.go(k),"nav")
            item.setCheckable(True)
            item.setIconSize(QSize(21,21))
            self.nav[key]=item
            b.addWidget(item)
            if key=="server":
                b.addSpacing(20)
        b.addStretch()
        self.api_status=button("",lambda:self.go("api"),"flat")
        b.addWidget(self.api_status)
        b.addSpacing(5)
        version=label("  v"+__version__+" Beta","small")
        self.collapsible.extend([version,self.api_status])
        b.addWidget(version)
        b.addSpacing(5)
        layout.addWidget(rail)
        right=QVBoxLayout();right.setContentsMargins(0,0,0,0);right.setSpacing(0)
        top,bar=frame("top",gap=12,pad=16,h=True)
        bar.addWidget(label(t("当前目标","Target"),"caption"))
        entries=[(t("本机","Local")+"  /  "+platform.node(),"local")]
        entries.extend(("SSH  /  "+s["name"],s["id"]) for s in self.store.doc["servers"])
        self.target=select(entries,self.uid)
        self.target.setMinimumContentsLength(17)
        self.target.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.target.setMinimumWidth(212)
        self.target.setMaximumWidth(325)
        self.target.currentIndexChanged.connect(self.choose)
        bar.addWidget(self.target,1)
        manage=button("",lambda:self.go("server"),"","server")
        manage.setToolTip(t("管理服务器","Manage servers"))
        manage.setFixedWidth(44)
        bar.addWidget(manage)
        bar.addStretch()
        self.run_state=label("","small")
        bar.addWidget(self.run_state)
        self.monitor_state=label("","pill")
        bar.addWidget(self.monitor_state)
        self.language=select([("简体中文","zh-CN"),("English","en")],self.lang)
        self.language.setMinimumWidth(117)
        self.language.currentIndexChanged.connect(self.switch_lang)
        bar.addWidget(self.language)
        right.addWidget(top)
        self.scroll=QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        right.addWidget(self.scroll,1)
        layout.addLayout(right,1)
        self.go(self.page_id)
        self.badges()
        self.responsive()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,"rail"):
            self.responsive()

    def responsive(self):
        compact=self.width()<1040
        self.rail.setFixedWidth(80 if compact else 205)
        for w in self.collapsible:
            w.setVisible(not compact)
        for key,button in self.nav.items():
            title=self.t(*PAGES[key][:2])
            button.setToolTip(title)
            button.setText("" if compact else "  "+title)
        if hasattr(self,"page"):
            pad=13 if self.height()<745 else 22
            self.page.layout().setContentsMargins(pad,pad,pad,pad)
            if isinstance(self.page,Dashboard):
                self.page.compact(self.height()<745)

    def badges(self):
        self.target.setEnabled(self.job is None)
        self.nav["server"].setEnabled(not self.job)
        idle=self.t("○  已暂停","○  Paused") if self.timeline.snapshot(1)["samples"] else self.t("○  未采样","○  Idle")
        self.monitor_state.setText(self.t("●  监控中","●  Live") if self.monitoring else idle)
        self.run_state.setText(self.t("测试运行中","Benchmark active") if self.job is not None else "")
        self.api_status.setText(("●  API  127.0.0.1:"+str(self.bridge.port)) if self.bridge.server else self.t("○  API 已关闭","○  API offline"))

    def host(self):
        return None if self.uid=="local" else self.store.server(self.uid)

    def credentials(self,entry):
        from PySide6.QtWidgets import QInputDialog,QLineEdit
        _,_,node=remote.prepare(entry["path"],"auto")
        if node is None:
            return True,None
        try:
            login=self.store.session(entry)
        except (OSError,ValueError):
            login=None
        if login:
            return True,login
        secret,ok=QInputDialog.getText(self,self.t("账号密码登录","Password sign-in"),
            node.display+"\n"+self.t("SSH 登录密码（仅本次会话）","SSH password (session only)"),
            QLineEdit.Password)
        if not ok or not secret:
            return False,None
        login=password_ssh.Login(node,secret)
        self.store.sessions[entry["id"]]=login
        return True,login

    def choose(self,*_):
        self.select_host(self.target.currentData())

    def select_host(self,uid):
        if self.job:
            notice(self,"InferFit",self.t("任务运行中，不能更改目标。","Wait until the current task finishes."))
            return
        self.stop_monitor()
        self.custom_settings.pop(uid,None)
        self.uid=uid
        self.store.update(active=uid)
        self.timeline.reset(uid)
        self.build()

    def switch_lang(self,*_):
        self.lang=self.language.currentData()
        self.store.update(lang=self.lang)
        self.build()

    def go(self,key):
        if self.job and key=="server":
            return
        self.page_id=key
        prev=self.scroll.takeWidget()
        if prev:
            prev.deleteLater()
        for name,b in self.nav.items():
            selected=name==key
            b.setChecked(selected)
            b.setIcon(icon("provider" if name=="providers" else name,MINT if selected else MUTED))
        self.page=PAGES[key][2](self)
        self.page.setObjectName("root")
        self.page.layout().setContentsMargins(24,20,24,19)
        self.page.setMinimumWidth(790)
        self.scroll.setWidget(self.page)
        self.scroll.verticalScrollBar().setValue(0)
        self.responsive()

    def sign_in(self,path=None):
        """Prefill an existing account without connecting or overwriting a key file."""
        from .dialogs import ServerEditor
        entry=None
        if path is not None:
            import json
            args,_=remote.command(path,"auto")
            base=json.loads(Path(path).read_text(encoding="utf-8-sig"))["ssh"]
            # Reuse only a matching account. Keep external key profiles intact.
            for candidate in self.store.doc["servers"]:
                if candidate["destination"]!=args[-2]:
                    continue
                candidate_path=Path(candidate["path"]).resolve()
                if candidate_path.parent!=self.store.root/"profiles":
                    continue
                try:
                    _,_,node=remote.prepare(candidate_path,"auto")
                    if not node or node.port!=base.get("port",22):
                        continue
                except (OSError,ValueError,KeyError):
                    continue
                entry=candidate
                break
        self.go("server")
        dialog=ServerEditor(self,entry,prefill=path if entry is None else None)
        dialog.password_tab.setChecked(True)
        if dialog.address.text() and dialog.login.text():
            dialog.password.setFocus()
        if dialog.exec():
            self.select_host(dialog.uid)
        dialog.deleteLater()

    def submit(self,func,done,owner):
        def work():
            try:
                msg=(True,func())
            except Exception as exc:
                msg=(False,exc)
            self.events.put(("async",owner,done,msg))
        threading.Thread(target=work,daemon=True).start()

    def stop_monitor(self):
        self.tag+=1
        if self.stop_event:
            self.stop_event.set()
        self.monitoring=False

    def toggle_monitor(self):
        if self.monitoring:
            self.stop_monitor()
        else:
            server=self.host()
            login=None
            if server:
                try:
                    args,_=remote.command(server["path"],"watch")
                    if args[-2]!=server["destination"] or profile.load(server["path"])["hostname"]!=server["hostname"]:
                        raise ValueError(self.t("档案已变化，请重新导入。","Profile changed. Re-import it."))
                    ok,login=self.credentials(server)
                    if not ok:
                        return
                except (ValueError,OSError) as exc:
                    notice(self,"InferFit",error_text(self.t,exc))
                    return
            self.tag+=1
            tag=self.tag
            delay=self.store.doc["interval"]
            stop=self.stop_event=threading.Event()
            self.monitoring=True
            def receive(frame):
                self.events.put(("point",tag,frame))
            def run():
                error=None
                try:
                    if server:
                        observer.watch_remote(server["path"],stop,delay,receive,login)
                    else:
                        observer.stream(stop,delay,receive)
                except Exception as exc:
                    error=exc
                self.events.put(("stopped",tag,error))
            self.monitor_thread=threading.Thread(target=run,daemon=True)
            self.monitor_thread.start()
        self.badges()
        if isinstance(self.page,Dashboard):
            self.page.refresh()

    def tick(self):
        update=False
        while not self.events.empty():
            msg=self.events.get_nowait()
            if msg[0]=="async":
                _,owner,callback,result=msg
                if isValid(owner):
                    callback(*result)
            elif msg[1]==self.tag:
                if msg[0]=="point":
                    frame=msg[2]
                    if "sample" in frame:
                        frame["sample"]["time"]=datetime.fromisoformat(frame["sample"]["at"]).astimezone().strftime("%H:%M:%S")
                    self.timeline.add(frame)
                elif msg[0]=="stopped":
                    self.stop_monitor()
                    self.badges()
                    if msg[2]:
                        self.store.sessions.pop(self.uid,None)
                        notice(self,"InferFit",error_text(self.t,msg[2]))
                update=True
        if update and isinstance(self.page,Dashboard):
            self.page.refresh()
        if self.job:
            proc,path=self.job
            code=proc.poll()
            if path.exists():
                with path.open("rb") as log:
                    log.seek(max(0,os.fstat(log.fileno()).st_size-64000))
                    self.output=log.read().decode("utf-8","replace")
            if code is not None:
                if getattr(proc,"failure",None):
                    self.store.sessions.pop(self.uid,None)
                self.output+="\n"+self.t("任务退出码 ","Exit code ")+str(code)
                self.job=None
                self.badges()
            if isinstance(self.page,Jobs):
                self.page.refresh()

    def stop_api(self):
        if self.last_clip_token and self.last_clip_token==self.bridge.token and QApplication.clipboard().text()==self.bridge.token:
            QApplication.clipboard().clear()
        self.last_clip_token=None
        self.bridge.stop()

    def closeEvent(self,event):
        if self.job is not None:
            notice(self,"InferFit",self.t("请等待测试结束后退出。","Wait for the running benchmark before closing."))
            event.ignore()
            return
        self.stop_monitor()
        if self.monitor_thread:
            self.monitor_thread.join(timeout=1)
        self.stop_api()
        event.accept()


def main(argv=None):
    p=argparse.ArgumentParser(description="InferFit Studio")
    p.add_argument("--profile",type=Path)
    p.add_argument("--lang",choices=("en","zh-CN"))
    p.add_argument("--data-dir",type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--custom",action="store_true",help="Open custom inference settings without starting a test")
    mode.add_argument("--sign-in",action="store_true",help="Open password sign-in; --profile can prefill the account")
    args=p.parse_args(argv)
    app=application()
    try:
        store=Store(args.data_dir)
        lock=QLockFile(str(store.root/"desktop.lock"))
        if not lock.tryLock(100):
            raise RuntimeError("InferFit 已打开 / Already running")
        lang=args.lang or (LANG.get() if "--lang" in sys.argv or os.getenv("INFERFIT_LANG") else None)
        if args.sign_in and args.profile:
            remote.command(args.profile,"auto")
        window=Studio(store,lang,None if args.sign_in else args.profile)
    except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
        notice(None,"InferFit",str(exc))
        return 2
    window.show()
    if args.custom:
        window.go("test")
        window.page.mode.setCurrentIndex(window.page.mode.findData("custom"))
    if args.sign_in:
        def open_editor():
            try:
                window.sign_in(args.profile)
            except (OSError,ValueError,KeyError) as exc:
                notice(window,"InferFit",error_text(window.t,exc))
        QTimer.singleShot(0,open_editor)
    return app.exec()
