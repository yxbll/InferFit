"""Custom jobs carry prompt text in memory, never on a process command line."""
from argparse import Namespace
from pathlib import Path
import platform
import threading

from PySide6.QtWidgets import QCheckBox,QHBoxLayout,QPlainTextEdit,QVBoxLayout,QWidget

from .. import auto,custom,profile,remote
from ..i18n import LANG,text
from .design import DecimalSpin,Spin,edit,field,row,select


class Settings(QWidget):
    def __init__(self,win):
        super().__init__()
        t=win.t
        self.win=win
        self.lang=win.lang
        self.uid=win.uid
        saved=win.custom_settings.get(self.uid,{})
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(9)
        self.kind=select([(t("按长度生成","By input size"),"generated"),
                          (t("自填提示词","My prompt"),"prompt")],saved.get("kind"))
        self.inputs=edit(saved.get("inputs","2K"),t("例如 512, 2K, 8K","e.g. 512, 2K, 8K"))
        self.inputs.setToolTip(t("支持 1–8 档，逗号分隔。1K = 1024 token。",
                                 "1–8 comma-separated sizes. 1K = 1024 tokens."))
        self.examples=select([(t("常用组合","Presets"),None),("512, 1K, 2K","512, 1K, 2K"),
                              ("2K, 4K, 8K","2K, 4K, 8K"),("8K, 16K, 32K","8K, 16K, 32K")])
        self.examples.activated.connect(self.preset)
        layout.addLayout(row(self.kind,(self.inputs,1),self.examples))
        self.prompt=QPlainTextEdit()
        self.prompt.setPlaceholderText(t("粘贴自己的问题，按原文发送。服务端可能复用缓存。",
                                        "Paste your exact prompt. The server may reuse its cache."))
        self.prompt.setFixedHeight(74)
        self.prompt.setPlainText(saved.get("prompt",""))
        layout.addWidget(self.prompt)
        self.output=Spin()
        self.output.setRange(1,32768)
        self.output.setValue(saved.get("output",512))
        self.repeats=Spin()
        self.repeats.setRange(1,20)
        self.repeats.setValue(saved.get("repeats",3))
        self.temp=DecimalSpin()
        self.temp.setRange(0,2)
        self.temp.setSingleStep(.1)
        self.temp.setValue(saved.get("temperature",0))
        self.warm=QCheckBox(t("先预热","Warm up"))
        self.warm.setChecked(saved.get("warmup",True))
        fields=QHBoxLayout()
        for title,control in ((t("输出上限 · token","Output cap · tokens"),self.output),
                              (t("每档次数","Runs per size"),self.repeats),
                              (t("温度","Temperature"),self.temp)):
            fields.addLayout(field(title,control),1)
        fields.addWidget(self.warm)
        layout.addLayout(fields)
        self.kind.currentIndexChanged.connect(self.change)
        for signal in (self.inputs.textChanged,self.prompt.textChanged,self.output.valueChanged,self.repeats.valueChanged,
                       self.temp.valueChanged,self.warm.toggled):
            signal.connect(self.remember)
        self.change()

    def preset(self,*_):
        if self.examples.currentData():
            self.inputs.setText(self.examples.currentData())
            self.examples.setCurrentIndex(0)

    def change(self,*_):
        literal=self.kind.currentData()=="prompt"
        self.inputs.setVisible(not literal)
        self.examples.setVisible(not literal)
        self.prompt.setVisible(literal)
        self.remember()

    def remember(self,*_):
        # In-memory draft for this target only. No prompt or credentials go to Store.
        self.win.custom_settings.setdefault(self.uid,{}).update(kind=self.kind.currentData(),inputs=self.inputs.text(),prompt=self.prompt.toPlainText(),
            output=self.output.value(),repeats=self.repeats.value(),temperature=self.temp.value(),
            warmup=self.warm.isChecked())

    def settings(self):
        token=LANG.set(self.lang)
        try:
            settings={k:self.win.custom_settings[self.uid][k] for k in
                      ("kind","inputs","output","repeats","temperature","warmup")}
            if settings.pop("kind")=="prompt":
                settings.pop("inputs")
                settings["prompt"]=self.prompt.toPlainText()
                if not settings["prompt"].strip():
                    raise ValueError(text("请填写提示词。","Enter your prompt."))
            return custom.normalize(settings)
        finally:
            LANG.reset(token)


def describe(settings,lang):
    token=LANG.set(lang)
    try:
        return custom.describe(settings)
    finally:
        LANG.reset(token)


def prepare(server,settings,port,model):
    options=dict(settings,port=port,model=model.strip())
    settings=custom.normalize(options)
    if server:
        prepared=remote.prepare(server["path"],"auto",recipe=settings)
        if prepared[0][-2]!=server["destination"] or profile.load(server["path"])["hostname"]!=server["hostname"]:
            raise ValueError("SSH target changed. Re-import this profile.")
        return settings,prepared
    if profile.TARGET["hostname"] and profile.TARGET["hostname"]!=platform.node():
        raise ValueError("Local profile mismatch")
    return settings,None


class CustomJob:
    def __init__(self,root,tag,settings,prepared,login,folder,lang):
        self.code=None
        self.failure=None
        self.path=root/"logs"/(tag+".log")
        self.path.parent.mkdir(parents=True,exist_ok=True)
        log=self.path.open("xb")
        def write(msg):
            log.write(msg if isinstance(msg,bytes) else msg.encode("utf-8"))
            log.flush()
        def run():
            lang_token=LANG.set(lang)
            log_token=auto.LOG_SINK.set(write)
            status=2
            try:
                if prepared:
                    write(custom.describe(settings)+"\n")
                    if login:
                        status,result=remote.password_task(prepared,login,"auto",folder,write)
                    else:
                        status,result=remote.key_task(prepared,"auto",folder,log)
                    write(str(result)+"\n")
                else:
                    target=profile.TARGET
                    opts=Namespace(port=settings["port"],model=settings.get("model") or target["model"] or None,
                        quick=False,series=tag,custom=settings,no_copy=True,
                        local_target=dict(target,hostname=platform.node()),send=False,local_out=folder)
                    status=auto.live(opts,Path.home()/target["work_dir"]/"local")
            except Exception as exc:
                self.failure=type(exc).__name__
                write(text("自定义测试未完成","Custom benchmark failed")+" · "+self.failure+"\n")
            finally:
                auto.LOG_SINK.reset(log_token)
                LANG.reset(lang_token)
                log.close()
                self.code=status
        threading.Thread(target=run,daemon=True).start()

    def poll(self):
        return self.code
