"""Profile and provider editors. Network operations are explicit and asynchronous."""
from pathlib import Path
import json
import os
import re
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QFileDialog,
    QCheckBox,QSpinBox,QLineEdit,QPlainTextEdit,QButtonGroup,QStackedWidget,QWidget,
    QScrollArea,QDialogButtonBox)

from .. import providers, password_ssh
from .design import Spin, Combo
from .design import button,label,row,field,edit,select,notice,MINT,RED
from .store import scope


def error_text(t,exc):
    messages={
        "ssh_fields":("请填写服务器地址和用户名。","Enter the address and username."),
        "ssh_password":("请输入服务器的登录密码。","Enter the SSH account password."),
        "ssh_disabled":("服务器未启用 SSH 密码登录，请选择公钥登录。","Password login is disabled on the server. Use SSH key mode."),
        "ssh_changed":("服务器主机密钥与已信任记录不一致，已停止。请先核对主机身份。","Host key mismatch. Verify the server identity first."),
        "ssh_hosts":("无法读取已信任的主机记录。","Cannot read the trusted host keys."),
        "ssh_more_auth":("该账号还需其他身份验证方式。","This account needs additional authentication."),
        "ssh_rejected":("登录被拒绝。请检查用户名和密码并重新输入。","Sign-in rejected. Check the username and password."),
        "ssh_connection":("SSH 连接失败，请检查地址、端口和 SSH 服务。","SSH connection failed. Check the host, port and SSH service."),
        "ssh_linux":("已建立 SSH 连接，但未识别到兼容的 Linux 和 Python 3.10+。","SSH connected but Linux with Python 3.10+ was not detected."),
        "ssh_timeout":("SSH 操作超时。","SSH timed out."),
        "ssh_dependency":("请使用带密码登录的新版 EXE，或安装 Paramiko。","Use the new portable EXE or install Paramiko."),
        "ssh_unknown":("请在编辑页面重新验证主机指纹。","Recheck the fingerprint in the profile editor."),
        "ssh_limit":("SSH 返回内容过大。","SSH response is too large."),
        "Invalid or missing profile setting: ssh.host":("请输入 IP 地址或域名，不需要填写 http://。","Enter an IP or DNS name without http://."),
        "Invalid or missing profile setting: ssh.user":("请检查用户名，应填写登录账号。","Check the SSH username."),
        "Invalid or missing profile setting: hostname":("校验主机名不匹配或为空。","Hostname mismatch or missing hostname."),
        "connect":("无法连接，请检查服务和地址。","Cannot connect. Check the service and address."),
        "protocol":("不支持此协议。","Unsupported protocol."),
        "response":("响应格式与协议不匹配。","Unexpected response for this protocol."),
        "id":("ID 需以小写字母开头，限 48 个小写字母、数字、_ 或 -。","Use a lowercase letter first and up to 48 lowercase letters, digits, _ or -."),
        "name":("请填写显示名称。","Enter a display name."),
        "key":("请检查密钥，不能包含换行或空格。","Check the key for spaces or line breaks."),
        "address":("请填写服务根地址，不要附加查询参数或密钥。","Enter a base URL without a query or key."),
        "url":("请填写 API 地址。","Enter the API base URL."),
        "https":("非本机服务请使用 HTTPS。","Non-loopback providers require HTTPS."),
        "incomplete":("流式响应意外中断。","Incomplete streaming response."),
        "timeout":("请求超时。","Request timed out."),
        "HTTP 401":("密钥缺失或无效 (401)。","Missing or invalid API key (401)."),
        "HTTP 403":("服务拒绝了请求 (403)。","The service denied access (403)."),
        "HTTP 404":("未找到接口，请检查协议与地址 (404)。","Endpoint not found. Check protocol and URL (404)."),
        "HTTP 429":("服务限流或额度不足 (429)。","Rate or quota limit (429)."),
        "Duplicate provider ID":("此 ID 已使用。","Provider ID already in use."),
        "Duplicate name":("请输入唯一的显示名称。","Enter a unique display name."),
        "DPAPI":("系统无法读取此密钥，请重新输入。","The saved key cannot be read. Re-enter it."),
        "prompt":("请输入 1 到 8192 个字符。","Enter 1 to 8192 characters."),
        "model":("请填写有效的模型 ID。","Enter a valid model ID."),
        "empty_reply":("未返回正文，试试提高输出上限。","No reply text. Try a higher output limit."),
        "tls":("无法验证 HTTPS 连接。","Could not verify the HTTPS connection."),
        "too_large":("模型服务返回的数据过大。","The provider response was too large."),
    }
    msg=str(exc)
    return t(*messages[msg]) if msg in messages else msg[:400]


class Editor(QDialog):
    def __init__(self,window,title):
        super().__init__(window)
        self.window=window
        self.t=window.t
        self.setWindowTitle(title)
        self.resize(710,700)
        self.setMinimumSize(560,420)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(24,20,24,18)
        layout.setSpacing(12)
        layout.addWidget(label(title,"hero"))
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        inner=QWidget()
        inner.setObjectName("root")
        scroll.setWidget(inner)
        self.body=QVBoxLayout(inner)
        self.body.setContentsMargins(0,0,10,0)
        self.body.setSpacing(13)
        layout.addWidget(scroll,1)
        self.status=label("","caption",True)
        layout.addWidget(self.status)
        self.save=button(self.t("保存","Save"),self.submit,"primary")
        layout.addLayout(row(None,button(self.t("取消","Cancel"),self.reject),self.save))

    def showEvent(self,event):
        bounds=self.screen().availableGeometry()
        self.resize(min(self.width(),bounds.width()-50),min(self.height(),bounds.height()-75))
        self.move(bounds.center()-self.rect().center())
        super().showEvent(event)

    def fail(self,error):
        self.status.setStyleSheet("color:"+RED)
        self.status.setText(error_text(self.t,error))

    def submit(self):
        try:
            self.persist()
            self.accept()
        except (ValueError,OSError,KeyError,TypeError) as exc:
            self.fail(exc)


class ServerEditor(Editor):
    """One-click password onboarding. Never persist an unverified password."""
    def __init__(self,window,entry=None,prefill=None):
        t=window.t
        super().__init__(window,t("编辑服务器","Edit server") if entry else t("添加服务器","Add server"))
        self.entry=entry
        source=Path(entry["path"]) if entry else prefill
        self.raw=json.loads(Path(source).read_text(encoding="utf-8-sig")) if source else {}
        ssh=self.raw.get("ssh",{})
        tar=self.raw.get("target",{})
        self.busy=False
        self.cancelled=False
        self.original_node=None
        self.saved=None
        if entry and ssh.get("auth")=="password":
            self.original_node=password_ssh.Endpoint.from_ssh(ssh)
            try:
                self.saved=window.store.session(entry)
            except (ValueError,OSError):
                pass
        self.password_tab=button(t("账号密码","Password"),kind="seg")
        self.key_tab=button(t("SSH 公钥","SSH key"),kind="seg")
        self.methods=QButtonGroup(self)
        for widget in (self.password_tab,self.key_tab):
            widget.setCheckable(True)
            self.methods.addButton(widget)
        self.body.addLayout(row(self.password_tab,self.key_tab,None))
        self.hint=label("","caption",True)
        self.body.addWidget(self.hint)
        self.address=edit(ssh.get("host",""),t("服务器 IP 或域名","IP address or DNS name"))
        self.login=edit(ssh.get("user",""),t("Linux 登录用户名","Linux username"))
        self.port=Spin()
        self.port.setRange(1,65535)
        self.port.setValue(ssh.get("port",22))
        addr=QHBoxLayout()
        addr.addLayout(field(t("服务器地址","Server address"),self.address),4)
        addr.addLayout(field(t("SSH 端口","SSH port"),self.port),1)
        self.body.addLayout(addr)
        self.password=edit("",t("输入服务器登录密码","Enter server password"))
        self.password.setEchoMode(QLineEdit.Password)
        self.reveal=button(t("显示","Show"),self.toggle_password)
        self.remember=QCheckBox(t("在这台电脑上记住密码（Windows 加密）","Remember password on this PC (Windows encryption)"))
        self.remember.setVisible(os.name=="nt")
        self.remember.setChecked(bool(self.saved and entry.get("password_box")))
        self.has_password=QWidget()
        password_box=QVBoxLayout(self.has_password)
        password_box.setContentsMargins(0,0,0,0)
        password_box.setSpacing(9)
        password_box.addWidget(label(t("登录密码","Password"),"caption"))
        password_box.addLayout(row((self.password,1),self.reveal))
        password_box.addWidget(self.remember)
        self.body.addLayout(field(t("用户名","Username"),self.login))
        self.body.addWidget(self.has_password)
        self.has_key=QWidget()
        key=QVBoxLayout(self.has_key)
        key.setContentsMargins(0,0,0,0)
        self.hostname=edit(tar.get("hostname",""),t("远端 hostname 的精确值","Exact hostname on the server"))
        self.identity=edit("; ".join(ssh.get("identities",[])),t("留空使用系统默认身份，可用分号分隔","Default identity or paths separated by semicolons"))
        key.addLayout(field(t("校验主机名","Expected hostname"),self.hostname))
        key.addWidget(label(t("身份文件路径（可选）","Identity files (optional)"),"caption"))
        key.addLayout(row((self.identity,1),button(t("浏览","Browse"),self.browse)))
        self.body.addWidget(self.has_key)
        suggested=tar.get("hostname","")+t(" · 密码"," · Password") if prefill else ""
        self.name=edit(entry["name"] if entry else suggested,t("留空使用主机名","Defaults to the server hostname"))
        self.body.addLayout(field(t("显示名称（可选）","Display name (optional)"),self.name))
        self.expand=button(t("更多设置","More settings"),kind="flat")
        self.expand.setCheckable(True)
        self.body.addLayout(row(self.expand,None))
        self.more=QWidget()
        advanced=QVBoxLayout(self.more)
        advanced.setContentsMargins(0,0,0,0)
        self.api_port=Spin()
        self.api_port.setRange(1,65535)
        self.api_port.setValue(tar.get("port",8080))
        self.model=edit(tar.get("model",""),t("单模型时留空","Optional for a single model"))
        advanced.addLayout(row_field(t("模型 API 端口","Model API port"),self.api_port,t("模型 ID","Model ID"),self.model))
        self.checks=QWidget()
        details=QVBoxLayout(self.checks)
        details.setContentsMargins(0,0,0,0)
        self.cpu=edit(tar.get("cpu",""),t("可选，CPU 型号包含此文本","Optional CPU substring"))
        self.gpu=edit(tar.get("gpu",""),t("可选，完整 GPU 名称","Optional exact GPU name"))
        details.addLayout(row_field(t("CPU 核验","CPU check"),self.cpu,t("GPU 核验","GPU check"),self.gpu))
        advanced.addWidget(self.checks)
        self.workdir=edit(tar.get("work_dir",""),t("留空自动识别","Auto-detect"))
        advanced.addLayout(field(t("远端工作目录（主目录下的文件夹名）","Remote work folder under the home directory"),self.workdir))
        advanced.addWidget(label(t("基础档案不启用服务重启。调优请使用具备重启权限的完整档案。",
                                   "Basic profiles cannot restart services. Use an authorized tuning profile for sweeps."),"small",True))
        self.body.addWidget(self.more)
        self.more.hide()
        self.body.addStretch()
        self.expand.toggled.connect(self.advanced)
        self.methods.buttonToggled.connect(lambda b,on:self.switch() if on else None)
        for w in (self.address,self.login):
            w.textChanged.connect(self.changed)
        self.port.valueChanged.connect(self.changed)
        self.password.returnPressed.connect(self.submit)
        self.password_tab.setChecked(not entry or ssh.get("auth")=="password")
        self.key_tab.setChecked(not self.password_tab.isChecked())
        self.resize(610,635)
        self.changed()
        self.address.setFocus()

    def advanced(self,on):
        self.more.setVisible(on)
        self.expand.setText(self.t("收起设置","Fewer settings") if on else self.t("更多设置","More settings"))
        self.resize(self.width(),min(875 if on else 635,self.screen().availableGeometry().height()-90))

    def toggle_password(self):
        show=self.password.echoMode()==QLineEdit.Password
        self.password.setEchoMode(QLineEdit.Normal if show else QLineEdit.Password)
        self.reveal.setText(self.t("隐藏","Hide") if show else self.t("显示","Show"))

    def switch(self):
        pwd=self.password_tab.isChecked()
        self.has_password.setVisible(pwd)
        self.has_key.setVisible(not pwd)
        self.checks.setVisible(not pwd)
        self.save.setText(self.t("登录并保存","Sign in & save") if pwd else self.t("保存","Save"))
        self.hint.setText(self.t("填写地址、用户名和密码。登录后自动识别主机名和 CPU。",
                                 "Enter the address, username and password. Hostname and CPU are detected after login.") if pwd else
                          self.t("使用 OpenSSH 公钥。已有档案的原文件不变。","Use an OpenSSH key. Linked files are preserved."))
        if not pwd:
            self.password.clear()
        self.status.clear()

    def changed(self,*_):
        self.password.clear()
        self.status.clear()
        if self.saved and self.same_endpoint():
            self.password.setPlaceholderText(self.t("留空继续使用已验证的密码","Leave empty to reuse the verified password"))
        else:
            self.password.setPlaceholderText(self.t("输入服务器登录密码","Enter server password"))
            self.remember.setChecked(False)

    def same_endpoint(self):
        n=self.original_node
        return n and (n.host,n.port,n.user)==(self.address.text().strip(),self.port.value(),self.login.text().strip())

    def browse(self):
        path,_=QFileDialog.getOpenFileName(self,self.t("选择本机 SSH 身份文件","Choose local SSH identity"))
        if path:
            self.identity.setText(path)

    def submit(self):
        if self.busy:
            return
        if not self.password_tab.isChecked():
            super().submit()
            return
        try:
            host=self.address.text().strip()
            user=self.login.text().strip()
            if not host or not user:
                raise password_ssh.LoginError("ssh_fields")
            node=self.original_node if self.same_endpoint() else password_ssh.Endpoint(host,self.port.value(),user)
            pw=self.password.text()
            if not pw and self.saved and self.same_endpoint():
                pw=self.saved.password
            if self.password.echoMode()==QLineEdit.Normal:
                self.toggle_password()
            self.connect_login(password_ssh.Login(node,pw))
        except (ValueError,OSError) as exc:
            self.fail(exc)

    def reject(self):
        self.cancelled=True
        self.password.clear()
        self.saved=None
        super().reject()

    def connect_login(self,login):
        self.busy=True
        self.save.setEnabled(False)
        self.body.parentWidget().setEnabled(False)
        self.status.setStyleSheet("color:"+MINT)
        self.status.setText(self.t("正在验证服务器和账号…","Verifying server and account…"))
        def finish(ok,result):
            if self.cancelled:
                return
            self.busy=False
            self.save.setEnabled(True)
            self.body.parentWidget().setEnabled(True)
            self.status.setStyleSheet("")
            if isinstance(result,password_ssh.UnknownHost):
                prompt=self.t("首次连接。请与服务器管理员或可信控制台核对主机指纹。仅在一致时确认，随后才会发送密码。",
                              "First connection. Check this host fingerprint with the administrator or a trusted console before sending the password.")
                if notice(self,self.t("确认服务器身份","Verify server identity"),
                          login.endpoint.display+"\n\n"+result.fingerprint+"\n\n"+prompt,True):
                    self.connect_login(password_ssh.Login(login.endpoint.pinned(result.fingerprint),login.password))
                else:
                    self.status.setText(self.t("已取消，未发送密码。","Canceled. No password was sent."))
                return
            if not ok:
                self.fail(result)
                return
            pin,data=result
            verified=password_ssh.Login(login.endpoint.pinned(pin),login.password)
            try:
                self.persist(verified,data)
            except (OSError,ValueError,KeyError,TypeError) as exc:
                self.fail(exc)
                return
            self.password.clear()
            self.saved=None
            self.accept()
        self.window.submit(lambda:password_ssh.identify(login),finish,self)

    def persist(self,login=None,detected=None):
        original=self.raw.get("target",{})
        if login:
            ssh=login.endpoint.settings()
            target=dict(original,hostname=detected["hostname"],cpu=detected["cpu"],gpu="",
                        physical_cores=detected["physical_cores"],logical_cpus=detected["logical_cpus"])
            if not self.workdir.text().strip():
                target["work_dir"]=detected["work_dir"]
        else:
            ssh=dict(host=self.address.text().strip(),user=self.login.text().strip(),port=self.port.value(),
                     identities=[s.strip() for s in self.identity.text().split(";") if s.strip()])
            target=dict(original,hostname=self.hostname.text().strip(),cpu=self.cpu.text().strip(),
                        gpu=self.gpu.text().strip())
        target.update(port=self.api_port.value(),model=self.model.text().strip())
        if self.workdir.text().strip():
            target["work_dir"]=self.workdir.text().strip()
        if original.get("allow_restart") and (ssh!=self.raw.get("ssh") or target!=original):
            if not notice(self,self.t("连接已修改","Connection changed"),self.t("新副本将关闭重启权限。继续吗？","The new copy will disable restarts. Continue?"),True):
                raise ValueError(self.t("未保存","Not saved"))
            target["allow_restart"]=False
        uid=self.entry["id"] if self.entry else None
        self.uid=self.window.store.save_server(self.name.text().strip() or target["hostname"],dict(ssh=ssh,target=target),
                                               uid,login=login,remember=self.remember.isChecked())


def row_field(a,x,b,y):
    box=QHBoxLayout()
    box.addLayout(field(a,x),1)
    box.addLayout(field(b,y),1)
    return box


class ProviderEditor(Editor):
    def __init__(self,window,record=None,preset=None):
        t=window.t
        super().__init__(window,t("编辑提供商","Edit provider") if record else t("添加模型提供商","Add model provider"))
        self.resize(744,778)
        self.old=record
        data=record or preset or {}
        self.built=button(t("服务预设","Provider presets"),kind="seg")
        self.custom=button(t("自定义模型 API","Custom model API"),kind="seg")
        self.segment=QButtonGroup(self)
        for b in (self.built,self.custom):
            b.setCheckable(True)
            self.segment.addButton(b)
        self.custom.setChecked(True)
        self.body.addLayout(row(self.built,self.custom,None))
        self.templates=select([(v[0],k) for k,v in providers.PROTOCOLS.items()])
        self.templates.hide()
        self.body.addWidget(self.templates)
        self.body.addWidget(label(t("连接兼容的在线服务或自部署模型。使用 API 根地址，密钥只发给选择的提供商。",
            "Connect a hosted or self-hosted model using its API base URL. Keys go only to the selected provider."),"caption",True))
        self.pid=edit(data.get("id",""),"acme-gateway")
        self.pid.setReadOnly(bool(record))
        self.name=edit(data.get("name",""),t("显示名称","Display name"))
        self.body.addLayout(row_field("Provider ID",self.pid,t("显示名称","Display name"),self.name))
        self.body.addWidget(label(t("以小写字母开头，支持小写字母、数字、下划线与连字符。","Start with a lowercase letter. Use lowercase letters, digits, underscores and hyphens."),"small",True))
        self.protocol=select([(v[0],k) for k,v in providers.PROTOCOLS.items()],data.get("protocol","openai"))
        self.address=edit(data.get("url",""),"https://gateway.example/v1")
        self.body.addLayout(row_field(t("API 协议","API protocol"),self.protocol,t("API 地址","API base URL"),self.address))
        self.key=edit("",t("输入 API 密钥，本机服务可留空","API key, optional for local servers"))
        self.key.setEchoMode(QLineEdit.Password)
        self.body.addWidget(label(t("API 密钥","API key"),"caption"))
        self.showkey=button(t("显示","Show"),self.reveal)
        self.body.addLayout(row((self.key,1),self.showkey))
        self.remember=QCheckBox(t("使用 Windows 用户加密保存密钥","Save with Windows user encryption"))
        self.remember.setEnabled(os.name=="nt")
        self.remember.setChecked(bool(data.get("protected")))
        self.body.addLayout(row(self.remember,None,label(t("默认仅当前会话","Session only by default"),"small")))
        self.fetch=button(t("获取可用模型","Fetch models"),self.list_models,symbol="refresh")
        self.body.addLayout(row(label(t("模型","Models"),"section"),None,self.fetch))
        self.models=QPlainTextEdit()
        self.models.setPlainText("\n".join(data.get("models",[])))
        self.models.setPlaceholderText(t("自动获取或手动填写，每行一个模型 ID","Fetch or enter model IDs, one per line"))
        self.models.setMinimumHeight(96)
        self.body.addWidget(self.models,1)
        self.save.setText(t("保存更改","Save changes") if record else t("创建提供商","Create provider"))
        if record:
            try:
                self.key.setText(window.store.secret(record))
            except ValueError as exc:
                self.fail(exc)
        self.protocol.currentIndexChanged.connect(self.changed)
        self.address.textChanged.connect(self.changed)
        self.built.clicked.connect(self.choose_template)
        self.templates.currentIndexChanged.connect(self.choose_template)
        self.custom.clicked.connect(lambda:self.templates.hide())

    def choose_template(self):
        self.templates.show()
        k=self.templates.currentData()
        self.protocol.setCurrentIndex(self.protocol.findData(k))
        self.address.setText(providers.PROTOCOLS[k][1])
        if not self.old and (not self.pid.text() or self.pid.text() in providers.PROTOCOLS):
            self.pid.setText(k)
        if not self.name.text() or self.name.text() in {v[0] for v in providers.PROTOCOLS.values()}:
            self.name.setText(providers.PROTOCOLS[k][0])

    def changed(self):
        # Never reuse a credential or model selection after changing the destination.
        self.key.clear()
        self.models.clear()
        self.remember.setChecked(False)
        self.status.clear()

    def reveal(self):
        visible=self.key.echoMode()==QLineEdit.Normal
        self.key.setEchoMode(QLineEdit.Password if visible else QLineEdit.Normal)
        self.showkey.setText(self.t("显示","Show") if visible else self.t("隐藏","Hide"))

    def list_models(self):
        proto,url,key=self.protocol.currentData(),self.address.text().strip(),self.key.text()
        self.fetch.setEnabled(False)
        self.save.setEnabled(False)
        self.status.setText(self.t("正在读取模型列表…","Fetching models…"))
        def finish(ok,value):
            self.fetch.setEnabled(True)
            self.save.setEnabled(True)
            if (proto,url,key)!=(self.protocol.currentData(),self.address.text().strip(),self.key.text()):
                self.status.clear()
                return
            if ok:
                self.models.setPlainText("\n".join(value))
                self.status.setStyleSheet("color:"+MINT)
                self.status.setText(self.t(f"发现 {len(value)} 个模型",f"Found {len(value)} models"))
            else:
                self.fail(value)
        self.window.submit(lambda:providers.fetch_models(proto,url,key),finish,self)

    def persist(self):
        rec=dict(id=self.pid.text(),name=self.name.text(),protocol=self.protocol.currentData(),
                 url=self.address.text(),models=[s.strip() for s in self.models.toPlainText().splitlines() if s.strip()])
        self.pid_value=self.window.store.save_provider(rec,self.key.text(),self.remember.isChecked(),
                    self.old["id"] if self.old else None)["id"]
