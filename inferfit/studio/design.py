"""Dark desktop theme and lightweight, resolution-independent chart primitives."""
from datetime import datetime
from math import ceil
from PySide6.QtCore import Qt,QPointF,QRectF,QSize
from PySide6.QtGui import (QColor,QFont,QIcon,QPainter,QPainterPath,QPen,QPixmap,
                           QLinearGradient,QBrush)
from PySide6.QtWidgets import (QWidget,QFrame,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,
                               QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,
                               QLineEdit,QComboBox,QMessageBox,QSizePolicy)

MINT="#50e3ba"
BLUE="#78acff"
PURPLE="#bb9aff"
GOLD="#f2b96d"
MUTED="#99a9be"
RED="#ff8585"
INK="#0d1119"

STYLE="""
* {font-family:'Segoe UI','Microsoft YaHei UI','Noto Sans CJK SC',sans-serif;font-size:14px;color:#ebeff6;outline:0}
QWidget#root,QMainWindow,QDialog,QMessageBox {background:#0e121a}
QFrame#rail {background:#131821;border-right:1px solid #252d3b}
QFrame#top {background:#11161f;border-bottom:1px solid #242d3b}
QFrame#card {background:#171e29;border:1px solid #293342;border-radius:14px}
QFrame#plain {background:#111721;border:1px solid #252e3e;border-radius:10px}
QFrame#divider {background:#2b3240;max-height:1px}
QLabel {background:transparent;border:0}
QLabel#hero {font-size:25px;font-weight:700;letter-spacing:-0.5px}
QLabel#brand {font-size:21px;font-weight:700;letter-spacing:-0.6px}
QLabel#section {font-size:16px;font-weight:600}
QLabel#caption {color:#9dacc1;font-size:13px}
QLabel#small {color:#9dacc1;font-size:12px}
QLabel#overline {color:#7e8fa8;font-family:'Segoe UI','Microsoft YaHei UI';font-size:11px;letter-spacing:1.2px;font-weight:700}
QLabel#number {font-family:'Segoe UI','Microsoft YaHei UI';font-size:26px;font-weight:600}
QLabel#pill {color:#52dfba;background:#14362f;font-size:12px;font-weight:600;border-radius:6px;padding:4px 9px}
QPushButton {background:#232d3c;border:1px solid #344257;border-radius:8px;min-height:20px;padding:7px 14px;font-weight:500}
QPushButton:hover {background:#2d3b4d;border-color:#526680}
QPushButton:pressed {background:#17212d}
QPushButton:disabled {background:#1a212c;border-color:#262f3c;color:#647288}
QPushButton:focus,QComboBox:focus,QLineEdit:focus,QPlainTextEdit:focus {border-color:#53d9b4}
QPushButton#primary {background:#54e0ba;color:#0b2824;font-weight:700;border:1px solid #6be7c4}
QPushButton#primary:hover {background:#82efcf}
QPushButton#primary:disabled {background:#1d3a36;border-color:#25433f;color:#789790}
QPushButton#danger {color:#ff9a9e;background:#39252c;border-color:#58323c}
QPushButton#nav {background:transparent;text-align:left;color:#aab8ca;border:1px solid transparent;padding:11px 13px;font-size:14px;border-radius:9px}
QPushButton#nav:hover {background:#1d2532;color:#fff}
QPushButton#nav:checked {color:#69ebc7;background:#19342f;border-color:#23433c;font-weight:600}
QPushButton#flat {background:transparent;border-color:transparent;color:#9db0c9}
QPushButton#flat:hover {background:#202a37;color:#fff}
QPushButton#seg {background:#1b2230;color:#a8b5c8;border:1px solid #2b3442;border-radius:7px}
QPushButton#seg:checked {color:#d7fff2;background:#18352f;border-color:#397969}
QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QTextEdit {background:#0f151e;border:1px solid #313c4d;border-radius:8px;selection-background-color:#205f55;padding:8px 10px}
QComboBox,QSpinBox,QDoubleSpinBox {min-height:20px}
QComboBox {padding-right:22px}
QComboBox::drop-down {border:none;width:26px}
QComboBox QAbstractItemView {color:#edf3fd;background:#1e2735;selection-color:#b5ffeb;selection-background-color:#23443d;padding:4px;outline:none;border:1px solid #354352}
QComboBox:disabled,QLineEdit:disabled,QSpinBox:disabled {color:#707f93;background:#151b24}
QToolTip {color:#f5f9ff;background:#1e2836;padding:6px;border:1px solid #38465c}
QTableView,QListWidget {background:#171e29;alternate-background-color:#19212e;border:0;gridline-color:#283241;selection-background-color:#1c3a38;selection-color:#ddfff6}
QTableView::item {border-bottom:1px solid #253040;padding:6px}
QTableView::item:selected {background:#1c3a38}
QHeaderView::section {color:#9dacc1;background:#121922;padding:9px;border:none;font-size:12px;font-weight:600;text-align:left}
QTableCornerButton::section {border:none;background:#121922}
QCheckBox {spacing:9px}
QCheckBox::indicator {width:15px;height:15px;border:1px solid #53627b;border-radius:4px;background:#111721}
QCheckBox::indicator:checked {background:#54e0ba;border:3px solid #1f5245;width:11px;height:11px}
QCheckBox::indicator:disabled {border-color:#384452}
QSpinBox::up-button,QSpinBox::down-button,QDoubleSpinBox::up-button,QDoubleSpinBox::down-button {background:#242e3d;border:0;width:19px}
QSpinBox::up-button {border-top-right-radius:7px}
QSpinBox::down-button {border-bottom-right-radius:7px}
QSpinBox::up-button:hover,QSpinBox::down-button:hover {background:#304055}
QScrollArea,QStackedWidget {border:0;background:transparent}
QScrollBar:vertical {border:none;background:transparent;width:9px}
QScrollBar:horizontal {border:none;background:transparent;height:9px}
QScrollBar::handle {background:#344155;border-radius:4px;min-width:28px;min-height:28px}
QScrollBar::handle:hover {background:#4d5f76}
QScrollBar::add-line,QScrollBar::sub-line {height:0;width:0}
QScrollBar::add-page,QScrollBar::sub-page {background:transparent}
QProgressBar {background:#293342;border:0;border-radius:3px;min-height:5px;max-height:5px}
QProgressBar::chunk {background:#52e0b8;border-radius:3px}
"""


def icon(name,color=MUTED,size=20):
    canvas=QPixmap(size*2,size*2)
    canvas.fill(Qt.transparent)
    p=QPainter(canvas)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size/12,size/12)
    p.setPen(QPen(QColor(color),1.65,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    def box(x,y,w,h,r=2):
        p.drawRoundedRect(QRectF(x,y,w,h),r,r)
    def circle(x,y,r):
        p.drawEllipse(QPointF(x,y),r,r)
    def line(*points):
        for a,b in zip(points,points[1:]):
            p.drawLine(QPointF(*a),QPointF(*b))
    if name=="logo":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(MINT))
        box(1,1,22,22,6)
        p.setPen(QPen(QColor("#09281f"),2.1,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        line((4.7,13),(8,13),(11,6),(14,18),(16.8,11),(19.5,11))
    elif name=="monitor":
        line((2,12),(6,12),(9,5),(14,19),(17,12),(22,12))
    elif name=="server":
        for y in (3,14):
            box(3,y,18,7);circle(6.8,y+3.5,.65);line((12,y+3.5),(18,y+3.5))
    elif name=="api":
        line((8,6),(2,12),(8,18));line((16,6),(22,12),(16,18));line((14,3),(10,21))
    elif name=="models":
        line((2,7),(12,2),(22,7),(12,12),(2,7));line((2,12),(12,17),(22,12));line((2,17),(12,22),(22,17))
    elif name=="provider":
        circle(12,12,4);circle(12,12,9);line((12,1),(12,5));line((12,19),(12,23));line((1,12),(5,12));line((19,12),(23,12))
    elif name=="test":
        box(4,3,16,18,3);line((8,9),(16,9));line((8,14),(11,17),(16,12))
    elif name=="plus":
        line((12,4),(12,20));line((4,12),(20,12))
    elif name=="play":
        line((6,4),(19,12),(6,20),(6,4))
    elif name=="stop":
        box(5,5,14,14)
    elif name=="folder":
        line((2,19),(2,5),(9,5),(11,8),(22,8),(22,19),(2,19))
    elif name=="cpu":
        box(5,5,14,14);box(9,9,6,6,1)
        for x in [8,12,16]:
            line((x,2),(x,5));line((x,19),(x,22));line((2,x),(5,x));line((19,x),(22,x))
    elif name=="gpu":
        box(2,5,20,13);circle(8,11.5,3.3);line((15,10),(19,10));line((15,13),(19,13));line((6,21),(16,21))
    elif name=="ram":
        box(2,6,20,11)
        for x in [6,10,14,18]:
            line((x,10),(x,13));line((x,17),(x,20))
    elif name=="clock":
        circle(12,12,9);line((12,6),(12,12),(16,15))
    elif name=="pc":
        box(2,4,20,13);line((12,17),(12,20));line((7,21),(17,21))
    elif name=="copy":
        box(8,8,12,13);line((15,5),(15,3),(3,3),(3,15),(5,15))
    elif name=="refresh":
        p.drawArc(QRectF(4,4,16,16),45*16,285*16);line((19,3),(19,8),(14,8))
    elif name=="download":
        line((12,3),(12,15));line((7,10),(12,15),(17,10));line((3,15),(3,20),(21,20),(21,15))
    else:
        circle(12,12,8)
    p.end()
    canvas.setDevicePixelRatio(2)
    return QIcon(canvas)


def label(text="",kind="",wrap=False):
    w=QLabel(str(text))
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(kind)
    w.setWordWrap(wrap)
    return w


def button(text,slot=None,kind="",symbol=None):
    b=QPushButton(text)
    b.setObjectName(kind)
    b.setCursor(Qt.PointingHandCursor)
    b.setAutoDefault(False)
    if symbol:
        b.setIcon(icon(symbol,"#0d322a" if kind=="primary" else MUTED,17))
    if slot:
        b.clicked.connect(lambda _=False:slot())
    return b


def frame(kind="card",gap=12,pad=18,h=False):
    w=QFrame()
    w.setObjectName(kind)
    box=QHBoxLayout(w) if h else QVBoxLayout(w)
    box.setContentsMargins(pad,pad,pad,pad)
    box.setSpacing(gap)
    return w,box


def row(*widgets,gap=10):
    box=QHBoxLayout()
    box.setContentsMargins(0,0,0,0)
    box.setSpacing(gap)
    for widget in widgets:
        if widget is None:
            box.addStretch(1)
        elif isinstance(widget,tuple):
            box.addWidget(*widget)
        else:
            box.addWidget(widget)
    return box


def field(title,editor):
    box=QVBoxLayout()
    box.setSpacing(6)
    box.addWidget(label(title,"caption"))
    box.addWidget(editor)
    return box


def edit(value="",hint=""):
    w=QLineEdit(str(value))
    w.setPlaceholderText(hint)
    w.setClearButtonEnabled(True)
    return w


def arrow(p,x,y,up=False):
    height=-2 if up else 2
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("#9aacc6"),1.6,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.drawLine(QPointF(x-4,y-height),QPointF(x,y+height))
    p.drawLine(QPointF(x,y+height),QPointF(x+4,y-height))


class Combo(QComboBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        arrow(p,self.width()-15,self.height()/2)
        p.end()


from PySide6.QtWidgets import QSpinBox as QtSpinBox,QDoubleSpinBox


class SpinArrows:
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        for up,center in ((True,.25),(False,.75)):
            arrow(p,self.width()-10,self.height()*center,up)
        p.end()


class Spin(SpinArrows,QtSpinBox):
    pass


class DecimalSpin(SpinArrows,QDoubleSpinBox):
    pass


def select(items,current=None):
    w=Combo()
    for title,value in items:
        w.addItem(title,value)
    if current is not None:
        w.setCurrentIndex(max(0,w.findData(current)))
    return w


def notice(parent,title,body,ask=False):
    w=QMessageBox(parent)
    w.setWindowTitle(title)
    w.setTextFormat(Qt.PlainText)
    w.setText(body)
    w.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel if ask else QMessageBox.Ok)
    if ask:
        w.setDefaultButton(QMessageBox.Cancel)
    return w.exec()==QMessageBox.Ok


class Grid(QTableWidget):
    def __init__(self,headers,stretch=0):
        super().__init__(0,len(headers))
        self.setHorizontalHeaderLabels(headers)
        header=self.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter)
        header.setSectionResizeMode(QHeaderView.ResizeToContents)
        header.setSectionResizeMode(stretch,QHeaderView.Stretch)
        header.setMinimumSectionSize(85)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(43)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setMinimumHeight(110)

    def fill(self,rows):
        self.setRowCount(0)
        self.setRowCount(len(rows))
        for i,values in enumerate(rows):
            for j,value in enumerate(values):
                item=QTableWidgetItem(str(value))
                item.setToolTip(str(value).replace("&","&amp;").replace("<","&lt;"))
                self.setItem(i,j,item)
        if rows:
            self.selectRow(0)


class Plot(QWidget):
    def __init__(self,series,maximum=100,small=False):
        super().__init__()
        self.series=series
        self.maximum=maximum
        self.small=small
        self.samples=[]
        self.setMinimumHeight(44 if small else 145)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        if not small:
            self.setMouseTracking(True)
        self.hover=None

    def show_samples(self,points):
        self.samples=points[-120:]
        self.update()

    def leaveEvent(self,event):
        self.hover=None
        self.update()

    def mouseMoveEvent(self,event):
        self.hover=event.position().x()
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        values=self.samples
        left=0 if self.small else 34
        top=3 if self.small else 10
        right=self.width()-(0 if self.small else 8)
        bottom=self.height()-(3 if self.small else 25)
        width=max(1,right-left); height=max(1,bottom-top)
        end=max(1,len(values)-1)
        def x(i):
            return left+width*i/end
        maximum=self.maximum or max(1,ceil(1.08*max([s.get(k) or 0 for s in values for k,_ in self.series]+[1])))
        def y(val):
            return bottom-min(max(val/maximum,0),1)*height
        p.setFont(QFont("Segoe UI",8))
        if not self.small:
            for fraction in (0,.25,.5,.75,1):
                pos=bottom-fraction*height
                p.setPen(QColor("#283446"))
                p.drawLine(QPointF(left,pos),QPointF(right,pos))
                p.setPen(QColor("#8494aa"))
                p.drawText(QRectF(0,pos-8,left-6,16),Qt.AlignRight|Qt.AlignVCenter,str(round(fraction*maximum)))
            if values:
                for i in (0,end//2,end):
                    if i>=len(values) or (len(values)<4 and i==0 and end>1):
                        continue
                    stamp=values[i].get("time","")
                    p.drawText(QRectF(max(0,min(x(i)-28,right-56)),bottom+4,56,20),Qt.AlignCenter,stamp)
        for k,color in self.series:
            def segment(points):
                if not points:
                    return
                path=QPainterPath(points[0])
                for pt in points[1:]:
                    path.lineTo(pt)
                fill=QPainterPath(path)
                fill.lineTo(points[-1].x(),bottom)
                fill.lineTo(points[0].x(),bottom)
                fill.closeSubpath()
                grad=QLinearGradient(0,top,0,bottom)
                tint=QColor(color);tint.setAlpha(52)
                grad.setColorAt(0,tint)
                tint.setAlpha(3);grad.setColorAt(1,tint)
                p.fillPath(fill,grad)
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(color),1.7,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
                p.drawPath(path)
                p.setBrush(QColor(color))
                p.setPen(Qt.NoPen)
                p.drawEllipse(points[-1],2.6,2.6)
            pts=[]
            for i,sample in enumerate(values):
                v=sample.get(k)
                if v is None:
                    segment(pts)
                    pts=[]
                else:
                    pts.append(QPointF(x(i),y(v)))
            segment(pts)
        if self.hover is not None and values and not self.small:
            i=min(len(values)-1,max(0,round((self.hover-left)/width*end)))
            p.setPen(QPen(QColor("#7788a4"),1,Qt.DashLine))
            p.drawLine(QPointF(x(i),top),QPointF(x(i),bottom))
            start=max(3,min(x(i)+8,self.width()-133))
            p.setBrush(QColor("#0a1019"))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(start,top,128,24+len(self.series)*19),7,7)
            p.setPen(QColor("#eeeefa"))
            p.drawText(QPointF(start+8,top+15),values[i].get("time",""))
            for j,(key,color) in enumerate(self.series):
                p.setPen(QColor(color))
                v=values[i].get(key)
                p.drawText(QPointF(start+8,top+34+19*j),key.split("_")[0].upper()+"   "+("—" if v is None else f"{v:.1f}"))
        p.end()
