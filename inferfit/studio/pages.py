"""Server manager, local inventory, provider studio and loopback API settings."""
import json
import os
from pathlib import Path
from PySide6.QtCore import Qt,QUrl
from PySide6.QtGui import QDesktopServices,QTextCursor
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFileDialog,QLineEdit,
    QPlainTextEdit,QSpinBox,QCheckBox,QApplication,QSizePolicy,QDialog,QComboBox)

from .design import Spin, Combo
from .design import frame,button,label,edit,row,select,Grid,notice,MINT,BLUE,GOLD,RED
from .dialogs import ServerEditor,ProviderEditor,error_text
from .. import catalog,profile,providers,remote


class Page(QWidget):
    def __init__(self,win):
        super().__init__()
        self.win=win
        self.store=win.store
        self.t=win.t
        self.box=QVBoxLayout(self)
        self.box.setContentsMargins(0,0,0,0)
        self.box.setSpacing(14)

    def heading(self,title,*actions):
        self.box.addLayout(row(label(title,"hero"),None,*actions))

    def note(self,msg):
        w=label(msg,"caption",True)
        self.box.addWidget(w)
        return w

    def error(self,exc):
        notice(self,"InferFit",error_text(self.t,exc))

    def confirm(self,message):
        return notice(self,self.t("请确认","Confirm"),message,True)


class Servers(Page):
    def __init__(self,win):
        super().__init__(win)
        t=self.t
        self.heading(t("服务器","Servers"),button(t("导入档案","Import JSON"),self.link,symbol="folder"),
                     button(t("添加服务器","Add server"),self.add,"primary","plus"))
        self.note(t("添加服务器时可用账号密码直接登录，也可使用 SSH 公钥或导入档案。",
                    "Sign in with a password or an SSH key, or import an existing profile."))
        panel,box=frame()
        self.grid=Grid([t("名称","Name"),"SSH",t("登录方式","Login"),t("主机名","Hostname"),"API",t("服务重启","Restarts")])
        self.refs=self.store.doc["servers"]
        entries=[]
        for s in self.refs:
            method="—"
            try:
                _,_,node=remote.prepare(s["path"],"auto")
                method=t("账号密码","Password") if node else t("公钥","Key")
                target=profile.load(s["path"])
                port=target["port"]
                allow=t("已允许","Allowed") if target["allow_restart"] else t("关闭","Off")
            except (OSError,ValueError):
                port="—"
                allow=t("检查档案","Check file")
            entries.append([s["name"],s["destination"],method,s["hostname"],port,allow])
        self.grid.fill(entries)
        for i,s in enumerate(self.refs):
            if s["id"]==win.uid:
                self.grid.selectRow(i)
        box.addWidget(self.grid,1)
        if not entries:
            box.addWidget(label(t("还没有服务器。可导入已有的 profile.local.json 文件。",
                                  "No servers yet. Import an existing profile.local.json to start."),"caption",True))
        actions=[button(t("使用此服务器","Select target"),self.choose,"primary"),
                 button(t("预检","Validate"),self.check),
                 button(t("测试连接","Test SSH"),self.verify),
                 button(t("编辑","Edit"),self.change),
                 button(t("移除","Remove"),self.remove,"danger")]
        for b in actions:
            b.setEnabled(bool(entries))
        self.verify_button=actions[2]
        box.addLayout(row(*actions[:3],None,*actions[3:]))
        self.grid.cellDoubleClicked.connect(lambda *_:self.choose())
        self.box.addWidget(panel,1)
        self.note(t("预检不会连接主机。开始远端监控时会建立 SSH 连接并临时运行采样程序，不重启模型服务。",
                    "Validation stays offline. Remote monitoring connects over SSH and runs a sampler without restarting the model service."))

    def item(self):
        return self.refs[self.grid.currentRow()]

    def link(self):
        file,_=QFileDialog.getOpenFileName(self,"JSON","","JSON (*.json)")
        if file:
            try:
                self.win.select_host(self.store.link(file))
            except (ValueError,OSError) as exc:
                self.error(exc)

    def choose(self):
        if self.refs:
            self.win.select_host(self.item()["id"])

    def check(self):
        try:
            args,_=remote.command(self.item()["path"],"auto")
            notice(self,"InferFit",self.t("配置有效，未连接","Valid profile. No connection was made.")+"\n"+args[-2])
        except (ValueError,OSError) as exc:
            self.error(exc)

    def verify(self):
        entry=self.item()
        try:
            ok,login=self.win.credentials(entry)
            if not ok:
                return
        except (ValueError,OSError) as exc:
            self.error(exc)
            return
        self.verify_button.setEnabled(False)
        self.verify_button.setText(self.t("连接中…","Connecting…"))
        def finish(ok,result):
            self.verify_button.setEnabled(True)
            self.verify_button.setText(self.t("测试连接","Test SSH"))
            if ok:
                notice(self,self.t("已连接","Connected"),entry["name"]+" · "+result)
            else:
                self.store.sessions.pop(entry["id"],None)
                self.error(result)
        self.win.submit(lambda:remote.verify(entry["path"],login),finish,self)

    def add(self):
        dialog=ServerEditor(self.win)
        if dialog.exec():
            self.win.select_host(dialog.uid)
        dialog.deleteLater()

    def change(self):
        try:
            dialog=ServerEditor(self.win,self.item())
            if dialog.exec():
                self.win.select_host(dialog.uid)
            dialog.deleteLater()
        except (ValueError,OSError) as exc:
            self.error(exc)

    def remove(self):
        if self.confirm(self.t("仅从列表中移除，不删除原档案或 SSH 密钥。","Remove the link only? The profile file and keys stay on disk.")):
            self.store.unlink(self.item()["id"])
            self.win.select_host(self.store.doc["active"])


class Library(Page):
    def __init__(self,win):
        super().__init__(win)
        t=self.t
        self.scan=button(t("扫描本机","Scan local"),self.discover,"primary","refresh")
        self.heading(t("模型库","Models"),button(t("添加目录","Add folder"),self.browse,symbol="folder"),self.scan)
        self.note(t("仅查本机常用模型目录和回环服务，与你选择的 SSH 目标无关。不会加载模型或发送提示。",
                    "Checks this computer's model folders and loopback services only, regardless of SSH target. No weights are loaded or prompts sent."))
        self.roots=select([(t("默认目录及已添加目录","Default and added folders"),"")]+
                          [(s,s) for s in self.store.doc["folders"]])
        self.roots.setMinimumContentsLength(14)
        self.roots.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.port=Spin();self.port.setRange(1,65535);self.port.setValue(self.store.doc["port"])
        self.box.addLayout(row((self.roots,1),button(t("移除目录","Forget folder"),self.forget),
                               label(t("附加端口","Extra port"),"caption"),self.port))
        box,b=frame()
        self.search=edit("",t("按模型名、格式或来源筛选","Filter by model, format or source"))
        self.filter=select([(t("全部","All"),""),(t("服务列出","Served"),"service"),(t("磁盘文件","On disk"),"disk")])
        b.addLayout(row((self.search,1),self.filter))
        self.grid=Grid([t("模型","Model"),t("格式 / 协议","Format"),t("来源","Source"),t("状态","Status"),t("大小","Size")])
        b.addWidget(self.grid,1)
        self.detail=label("","small",True)
        self.detail.setTextInteractionFlags(Qt.TextSelectableByMouse)
        b.addWidget(self.detail)
        self.use=button(t("用于本机测试","Use locally"),self.local_test)
        self.attach=button(t("添加到提供商","Add provider"),self.open_item)
        self.copy=button(t("复制模型 ID / 路径","Copy ID / path"),self.copy_item,symbol="copy")
        self.count=label("","small")
        b.addLayout(row(self.count,None,self.copy,self.use,self.attach))
        self.box.addWidget(box,1)
        self.status=self.note("")
        self.grid.currentCellChanged.connect(self.selection)
        self.search.textChanged.connect(self.refresh)
        self.filter.currentIndexChanged.connect(self.refresh)
        self.grid.cellDoubleClicked.connect(lambda *_:self.open_item())
        self.refresh()

    def browse(self):
        folder=QFileDialog.getExistingDirectory(self,self.t("选择模型目录","Select model folder"))
        if folder:
            self.store.update(folders=list(dict.fromkeys([*self.store.doc["folders"],folder])))
            self.roots.clear()
            self.roots.addItem(self.t("默认及添加的目录","Default and added folders"),"")
            for f in self.store.doc["folders"]:
                self.roots.addItem(f,f)
            self.roots.setCurrentIndex(self.roots.findData(folder))
            self.discover()

    def forget(self):
        folder=self.roots.currentData()
        if folder:
            self.store.update(folders=[f for f in self.store.doc["folders"] if f!=folder])
            self.roots.removeItem(self.roots.currentIndex())
            self.discover()

    def discover(self):
        if self.win.scanning:
            return
        self.store.update(port=self.port.value())
        self.win.scanning=True
        self.scan.setEnabled(False)
        self.status.setText(self.t("正在读取服务列表与文件元数据…","Reading model catalogs and file metadata…"))
        folders=list(self.store.doc["folders"])
        port=self.port.value()
        win=self.win
        def complete(ok,value):
            win.scanning=False
            if ok:
                win.catalog=value
            if isinstance(win.page,Library):
                win.page.scan.setEnabled(True)
                if ok:
                    win.page.refresh()
                else:
                    win.page.error(value)
        win.submit(lambda:catalog.discover(folders,port),complete,win)

    def refresh(self,*_):
        t=self.t
        d=self.win.catalog
        rows=[]
        for service in d.get("services",[]):
            for model in service["models"]:
                rows.append(dict(name=model,kind=service["protocol"],source=service["name"],group="service",
                                 status=t("服务列出","Served"),detail=service["url"],size="—",service=service))
        for f in d.get("files",[]):
            rows.append(dict(name=f["name"],kind=f["kind"],source=t("本机目录","Disk"),group="disk",
                             status=t("分片缺失","Incomplete") if f["complete"] is False else t("仅文件","File only"),
                             detail=f["path"],size=f'{f["bytes"]/2**30:.2f} GiB'))
        self.entries=[r for r in rows if (not self.filter.currentData() or self.filter.currentData()==r["group"])
                      and self.search.text().casefold() in " ".join(str(x) for x in r.values()).casefold()]
        self.grid.fill([[r[k] for k in ("name","kind","source","status","size")] for r in self.entries])
        self.selection()
        self.count.setText(t(f"{len(self.entries)} 个结果",f"{len(self.entries)} results"))
        self.scan.setEnabled(not self.win.scanning)
        if self.win.scanning:
            self.status.setText(t("扫描中…","Scanning…"))
        elif not d:
            self.status.setText(t("点击扫描以查找 Ollama、LM Studio、本地 API 和模型文件。","Scan to find Ollama, LM Studio, local API models and weight files."))
        else:
            stats="  ·  ".join(s["url"].replace("http://127.0.0.1:","")+ "  "+
                (str(len(s["models"])) if s["status"]=="ok" else s["status"]) for s in d["services"])
            self.status.setText(stats+("  ·  "+t("已到目录扫描上限","Scan limit reached") if d["truncated"] else "")+
                ("  ·  "+t("跳过","Skipped")+f' {d["skipped"]}' if d["skipped"] else ""))

    def selection(self,*_):
        n=self.grid.currentRow()
        valid=0<=n<len(self.entries)
        self.attach.setEnabled(valid)
        self.copy.setEnabled(valid)
        r=self.entries[n] if valid else {}
        self.use.setEnabled(valid and "service" in r and not self.win.job)
        self.detail.setText(r.get("detail",""))
        self.attach.setText(self.t("添加到提供商","Add provider") if r.get("service") else self.t("打开目录","Open folder"))

    def local_test(self):
        from urllib.parse import urlsplit
        rec=self.entries[self.grid.currentRow()]
        self.win.bench_port=urlsplit(rec["service"]["url"]).port
        if self.win.uid!="local":
            if not self.confirm(self.t("切换到本机将停止远端监控并清空曲线。继续吗？","Switching to local stops the remote monitor and clears the chart. Continue?")):
                return
            self.win.select_host("local")
        self.win.go("test")
        self.win.page.model.setEditText(rec["name"])

    def copy_item(self):
        rec=self.entries[self.grid.currentRow()]
        QApplication.clipboard().setText(rec["name"] if "service" in rec else rec["detail"])

    def open_item(self):
        if not self.entries:
            return
        rec=self.entries[self.grid.currentRow()]
        if "service" not in rec:
            p=Path(rec["detail"])
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(p if p.is_dir() else p.parent)))
            return
        service=rec["service"]
        preset={**service,"id":"local-"+service["url"].split(":")[-1].split("/")[0]}
        dialog=ProviderEditor(self.win,preset=preset)
        if dialog.exec():
            self.win.go("providers")
        dialog.deleteLater()


class Providers(Page):
    def __init__(self,win):
        super().__init__(win)
        t=self.t
        self.heading(t("模型提供商","Model providers"),button(t("添加提供商","Add provider"),self.create,"primary","plus"))
        self.note(t("配置 OpenAI、Anthropic、Gemini 或 Ollama 服务。测试消息仅发送到选定的 API。",
                    "Configure OpenAI, Anthropic, Gemini or Ollama. Messages go only to the selected API."))
        panel,b=frame(pad=14)
        self.grid=Grid([t("显示名称","Name"),"ID",t("协议","Protocol"),t("模型数","Models"),t("密钥","Key")])
        self.grid.setMinimumHeight(115)
        self.items=self.store.doc["providers"]
        self.grid.fill([[p["name"],p["id"],p["protocol"],len(p["models"]),
                        t("系统加密","Encrypted") if p.get("protected") else
                        (t("会话","Session") if scope_present(self.store,p) else "—")] for p in self.items])
        self.grid.currentCellChanged.connect(self.choose)
        self.grid.cellDoubleClicked.connect(lambda *_:self.change())
        b.addWidget(self.grid)
        self.address=label("","small",True)
        self.buttons=[button(t("编辑 / 获取模型","Edit / Fetch models"),self.change),
                      button(t("移除","Remove"),self.remove,"danger")]
        b.addLayout(row((self.address,1),*self.buttons))
        self.box.addWidget(panel,1)
        panel,b=frame(pad=14)
        self.model=Combo()
        self.model.setMinimumContentsLength(16)
        self.model.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.limit=Spin();self.limit.setRange(1,1024);self.limit.setValue(128)
        self.stream=QCheckBox(t("流式","Stream"))
        self.send=button(t("发送测试","Send test"),self.test,"primary","play")
        b.addLayout(row(label(t("单次请求","Single request"),"section"),(self.model,1),label("Tokens","small"),self.limit,self.stream,self.send))
        self.question=edit("",t("输入测试消息（不自动保存，在线调用可能计费）","Test prompt · not saved · hosted requests may incur charges"))
        self.answer=QPlainTextEdit()
        self.answer.setReadOnly(True)
        self.answer.setPlaceholderText(t("回复将在这里显示","Replies appear here"))
        self.answer.setMinimumHeight(85)
        b.addWidget(self.question)
        b.addWidget(self.answer)
        self.status=label("","small",True)
        b.addWidget(self.status)
        self.box.addWidget(panel,1)
        self.choose()

    def choose(self,*_):
        selected=self.grid.currentRow()
        for b in self.buttons:
            b.setEnabled(selected>=0)
        self.model.clear()
        self.answer.clear()
        self.status.clear()
        if selected>=0:
            p=self.items[selected]
            self.model.addItems(p["models"])
            self.address.setText(p["url"])
        else:
            self.address.setText(self.t("还没有提供商，先添加一个。","Add a provider to get started."))
        self.send.setEnabled(bool(self.model.count()))

    def create(self):
        self.dialog(None)

    def change(self):
        self.dialog(self.items[self.grid.currentRow()])

    def dialog(self,record):
        dialog=ProviderEditor(self.win,record)
        if dialog.exec():
            self.win.go("providers")
        dialog.deleteLater()

    def remove(self):
        if self.confirm(self.t("移除此提供商及本机保存的密钥？","Remove the provider and its saved key?")):
            self.store.delete_provider(self.items[self.grid.currentRow()]["id"])
            self.win.go("providers")

    def test(self):
        t=self.t
        p=self.items[self.grid.currentRow()]
        prompt=self.question.text()
        if not prompt.strip():
            self.question.setFocus()
            return
        model=self.model.currentText()
        limit=self.limit.value()
        if not self.confirm(t("将发送一条真实请求，在线 API 可能计费。","Send a real request? Hosted APIs may charge for usage.")+"\n"+p["url"]+"\n"+model):
            return
        streaming=self.stream.isChecked()
        self.stream.setEnabled(False)
        self.send.setEnabled(False)
        self.grid.setEnabled(False)
        self.model.setEnabled(False)
        for b in self.buttons:b.setEnabled(False)
        self.answer.clear()
        self.status.setText(t("正在等待回复…","Waiting for a reply…"))
        def append(ok,value):
            self.answer.moveCursor(QTextCursor.End)
            self.answer.insertPlainText(value)
        def relay(chunk):
            self.win.events.put(("async",self,append,(True,chunk)))
        def finish(ok,result):
            self.stream.setEnabled(True)
            self.send.setEnabled(True);self.grid.setEnabled(True);self.model.setEnabled(True)
            for b in self.buttons:b.setEnabled(True)
            if ok:
                self.answer.setPlainText(result["text"])
                first=(t("首段 ","First text ")+str(result["first_s"])+" s   ·   ") if result["first_s"] is not None else ""
                self.status.setText(first+f'{result["elapsed_s"]:.2f} s   ·   {result["output_tokens"] or "—"} tokens')
            else:
                self.status.setText(error_text(t,result))
        self.win.submit(lambda:providers.complete(p["protocol"],p["url"],self.store.secret(p),model,prompt,limit,delta=relay if streaming else None),finish,self)


def scope_present(store,p):
    from .store import scope
    return bool(store.keys.get(scope(p)))


class Api(Page):
    def __init__(self,win):
        super().__init__(win)
        self.bridge=win.bridge
        t=self.t
        self.heading(t("本地 API","Local API"))
        self.note(t("仅监听此电脑的 127.0.0.1。每次启动生成新的会话令牌，退出应用后失效。",
                    "Binds only to 127.0.0.1. Each start creates a fresh session token that expires when the app closes."))
        w,b=frame()
        self.port=Spin();self.port.setRange(1024,65535);self.port.setValue(getattr(self.bridge,"port",18765))
        self.state=label("","section")
        self.toggle=button("",self.switch,"primary")
        b.addLayout(row(self.state,None,label(t("端口","Port"),"caption"),self.port,self.toggle))
        self.allow=QCheckBox(t("允许向已配置的模型转发对话请求（可能产生费用）","Allow chat requests to configured models (may incur charges)"))
        self.allow.setChecked(self.bridge.inference)
        b.addWidget(self.allow)
        self.token=QLineEdit()
        self.token.setReadOnly(True)
        self.token.setEchoMode(QLineEdit.Password)
        self.copy=button(t("复制令牌","Copy token"),self.copy_key,symbol="copy")
        b.addLayout(row(label("Bearer","caption"),(self.token,1),self.copy))
        self.box.addWidget(w)
        w,b=frame()
        b.addWidget(label(t("接口列表","Endpoints"),"section"))
        table=Grid([t("接口","Route"),t("内容","Data")],stretch=1)
        table.fill([["GET   /health",t("服务状态和版本","Service status and version")],
                    ["GET   /api/v1/metrics",t("当前目标的最新监控点","Latest monitor sample for selected target")],
                    ["GET   /api/v1/history",t("最近 300 个采样点","Last 300 samples")],
                    ["GET   /api/v1/servers",t("服务器 ID 与名称","Server IDs and display names")],
                    ["GET   /api/v1/models",t("上一次本地扫描的结果，隐藏路径","Last local scan without paths")],
                    ["GET   /v1/models",t("模型清单，provider/model","Configured provider/model list")],
                    ["POST  /v1/chat/completions",t("须显式启用，纯文本多轮 / 流式","Opt-in · text chat, JSON or SSE")]])
        b.addWidget(table)
        self.example=label("","small",True)
        self.example.setTextInteractionFlags(Qt.TextSelectableByMouse)
        b.addWidget(self.example)
        self.box.addWidget(w,1)
        self.port.valueChanged.connect(self.refresh)
        self.refresh()

    def copy_key(self):
        clipboard=QApplication.clipboard()
        self.win.last_clip_token=self.bridge.token
        clipboard.setText(self.bridge.token)
        self.copy.setText(self.t("已复制","Copied"))

    def switch(self):
        try:
            if self.bridge.server:
                self.win.stop_api()
                self.allow.setChecked(False)
            else:
                if self.allow.isChecked() and not self.confirm(self.t(
                    "持有本机令牌的程序可向已配置模型发送真实请求。确认开启？",
                    "Programs with this token can submit real requests to configured providers. Enable?")):
                    return
                self.bridge.start(self.port.value(),self.allow.isChecked())
            self.refresh()
            self.win.badges()
        except OSError as exc:
            self.error(exc)

    def refresh(self):
        t=self.t
        on=bool(self.bridge.server)
        self.state.setText(t("运行中","Listening") if on else t("未启动","Stopped"))
        self.copy.setText(t("复制令牌","Copy token"))
        self.toggle.setText(t("停止 API","Stop API") if on else t("启动 API","Start API"))
        self.port.setEnabled(not on)
        self.allow.setEnabled(not on)
        self.copy.setEnabled(on)
        self.token.setText(self.bridge.token)
        self.example.setText(f'curl.exe -H "Authorization: Bearer <TOKEN>" http://127.0.0.1:{self.port.value()}/health')
