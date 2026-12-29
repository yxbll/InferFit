"""Live dashboard for one explicitly selected host."""
import csv
from datetime import datetime
from statistics import mean

from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QGridLayout,QFileDialog,QProgressBar,QSizePolicy,QDialog,QTabWidget)
from .. import observer
from .design import (frame,row,button,label,icon,select,Plot,notice,Grid,
                     MINT,BLUE,GOLD,PURPLE,RED,MUTED)


def number(v,digits=0):
    return f"{v:,.{digits}f}" if observer.finite(v) else "—"


def legend(color,title):
    w=label("●  "+title,"caption")
    w.setStyleSheet("color:"+color+";font-weight:600")
    return w


def glyph(name,color):
    view=label()
    view.setPixmap(icon(name,color,19).pixmap(19,19))
    return view


class Stat:
    def __init__(self,title,symbol,color,unit):
        self.box,layout=frame(pad=15,gap=8)
        self.unit=unit
        layout.addLayout(row(glyph(symbol,color),label(title,"caption"),None))
        self.value=label("—","number")
        self.value.setMinimumWidth(50)
        self.value.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.bar=QProgressBar()
        self.bar.setRange(0,100)
        self.bar.setTextVisible(False)
        self.bar.setStyleSheet("QProgressBar::chunk{border-radius:3px;background:"+color+"}")
        self.note=label("—","small")
        self.note.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        layout.addWidget(self.value)
        layout.addWidget(self.bar)
        layout.addWidget(self.note)
        self.box.setMinimumHeight(139)

    def update(self,val,desc):
        self.value.setText(number(val,1)+" "+self.unit if observer.finite(val) else "—")
        self.bar.setValue(min(100,round(val)) if observer.finite(val) else 0)
        self.note.setText(desc)
        self.note.setToolTip(desc)


class Dashboard(QWidget):
    def __init__(self,window):
        super().__init__()
        self.win=window
        self.t=t=window.t
        self.layout_=QVBoxLayout(self)
        self.layout_.setContentsMargins(0,0,0,0)
        self.layout_.setSpacing(15)
        self.run=button("",window.toggle_monitor,"primary")
        self.rate=select([(t(f"{s} 秒",f"{s} s"),s) for s in (1,2,5)],window.store.doc["interval"])
        self.rate.currentIndexChanged.connect(lambda:window.store.update(interval=self.rate.currentData()))
        self.archive=button(t("历史","History"),self.history,symbol="clock")
        self.details=button(t("传感器","Sensors"),self.open_details,symbol="cpu")
        self.export=button(t("导出 CSV","Export CSV"),self.save,symbol="download")
        self.layout_.addLayout(row(label(t("实时监控","Live monitor"),"hero"),None,
                                    self.rate,self.archive,self.details,self.export,self.run))
        self.host=label("","caption",True)
        self.layout_.addWidget(self.host)
        cards=QGridLayout()
        cards.setSpacing(13)
        self.stats=[]
        for i,(title,symbol,color) in enumerate((("CPU","cpu",MINT),("GPU","gpu",BLUE),
                       (t("系统内存","System RAM"),"ram",PURPLE),(t("显存","VRAM"),"gpu",GOLD))):
            item=Stat(title,symbol,color,"%")
            self.stats.append(item)
            cards.addWidget(item.box,0,i)
            cards.setColumnStretch(i,1)
        self.layout_.addLayout(cards)
        charts=QGridLayout()
        charts.setSpacing(13)
        self.plots=[]
        for i,(title,keys) in enumerate(((t("处理器负载","Processor load"),[("cpu_pct",MINT,"CPU"),("gpu_pct",BLUE,"GPU")]),
                        (t("内存占用","Memory use"),[("ram_pct",PURPLE,"RAM"),("vram_pct",GOLD,"VRAM")]))):
            panel,box=frame(gap=10,pad=16)
            box.addLayout(row(label(title,"section"),None,*[legend(c,k) for _,c,k in keys]))
            plot=Plot([(k,c) for k,c,_ in keys])
            self.plots.append(plot)
            box.addWidget(plot,1)
            charts.addWidget(panel,0,i)
            charts.setColumnStretch(i,1)
        self.layout_.addLayout(charts,10)
        lower=QGridLayout()
        lower.setSpacing(13)
        self.sensors=[]
        for i,(title,key,unit,color) in enumerate([(t("GPU 温度","GPU temperature"),"temp_c","°C",GOLD),
                   (t("显卡功耗","GPU power"),"power_w","W",MINT),
                   (t("核心频率","SM clock"),"sm_mhz","MHz",BLUE),
                   ("PCIe RX","rx_mb_s","MB/s",PURPLE)]):
            w,box=frame(gap=5,pad=14)
            reading=label("—","section")
            box.addWidget(label(title,"caption"))
            box.addWidget(reading)
            spark=Plot([(key,color)],None,True)
            spark.setMaximumHeight(53)
            box.addWidget(spark)
            self.sensors.append((key,unit,reading,spark))
            lower.addWidget(w,0,i)
            lower.setColumnStretch(i,1)
        self.layout_.addLayout(lower)
        self.summary=label("","small",True)
        self.layout_.addWidget(self.summary)
        self.refresh()

    def compact(self,compact):
        self.layout_.setSpacing(9 if compact else 15)
        for stat in self.stats:
            stat.box.setMinimumHeight(110 if compact else 139)
            margin=10 if compact else 15
            stat.box.layout().setContentsMargins(margin,margin,margin,margin)
            stat.box.layout().setSpacing(4 if compact else 8)
        for plot in self.plots:
            plot.setMinimumHeight(108 if compact else 145)
            pad=10 if compact else 16
            plot.parentWidget().layout().setContentsMargins(pad,pad,pad,pad)
        for _,_,_,plot in self.sensors:
            plot.setMinimumHeight(27 if compact else 44)
            pad=10 if compact else 14
            plot.parentWidget().layout().setContentsMargins(pad,pad,pad,pad)

    def refresh(self):
        win=self.win
        t=self.t
        info=win.timeline.snapshot(120)
        hw=info["hardware"]
        points=info["samples"]
        running=win.monitoring
        self.rate.setEnabled(not running)
        self.run.setText(t("暂停监控","Pause") if running else t("开始监控","Start monitor"))
        self.run.setIcon(icon("stop" if running else "play","#10342a",17))
        self.export.setEnabled(bool(points))
        self.details.setEnabled(bool(points))
        if hw:
            gpu=next((g for g in hw["gpus"] if g["index"]==hw["gpu_index"]),{})
            self.host.setText("  ·  ".join(str(v) for v in [hw.get("cpu"),gpu.get("name"),hw.get("platform"),hw.get("source")] if v))
        else:
            gpu={}
            self.host.setText(t("正在读取传感器…","Connecting to sensors…") if running else
                              t("选择上方目标后开始采样。监控只读取传感器，不启动模型测试。",
                                "Choose a target above and start sampling. Monitoring does not run a benchmark."))
        last=points[-1] if points else {}
        def memory(which,total):
            amount=last.get(which+"_mib")
            if not observer.finite(amount):
                return t("等待采样","Waiting") if not points else t("未提供","Unavailable")
            return f"{amount/1024:.1f} / {number(total,1)} GiB"
        for stat,key,desc in zip(self.stats,("cpu_pct","gpu_pct","ram_pct","vram_pct"),(
            t("逻辑处理器 ","Logical CPUs  ")+str(hw.get("threads") or "—"),
            t("显存活动 ","Memory activity  ")+number(last.get("memory_active_pct"))+" %",
            memory("ram",hw.get("ram_gib")),memory("vram",gpu.get("total_gib")))):
            stat.update(last.get(key),desc)
        for plot in self.plots:
            plot.show_samples(points)
        for key,unit,reading,plot in self.sensors:
            value=last.get(key)
            reading.setText((number(value,1 if key=="power_w" else 0)+" "+unit) if observer.finite(value) else "—")
            plot.show_samples(points)
        if points:
            self.summary.setText(t(f"图表显示最近 {len(points)} 个采样点  ·  悬停查看数值  ·  缺失读数显示 —",
                                   f"Last {len(points)} samples  ·  Hover for values  ·  Missing readings are shown as —"))
        else:
            self.summary.setText(t("暂无采样。历史窗口可保留最多 300 个点，切换目标后清空。","No samples yet. Up to 300 points are kept until you change targets."))

    def history(self):
        from .history import read_points
        from pathlib import Path
        path,_=QFileDialog.getOpenFileName(self,self.t("打开监控数据","Open sensor recording"),
                        str(self.win.store.root),"InferFit (*.zip *.json *.jsonl *.csv)")
        if not path:
            return
        def ready(ok,result):
            self.archive.setEnabled(True)
            if not ok:
                notice(self,"InferFit",str(result))
                return
            dialog=HistoryView(self.win,Path(path),result)
            dialog.exec()
            dialog.deleteLater()
        self.archive.setEnabled(False)
        self.win.submit(lambda:read_points(path),ready,self)

    def open_details(self):
        d=SensorView(self.win)
        d.exec()
        d.deleteLater()

    def save(self):
        snap=self.win.timeline.snapshot()
        rows=snap["samples"]
        if not rows:
            return
        path,_=QFileDialog.getSaveFileName(self,"CSV","InferFit-"+datetime.now().strftime("%Y%m%d-%H%M%S")+".csv","CSV (*.csv)")
        if not path:
            return
        rows=[{**r,**r.get("cores",{})} for r in rows]
        keys=sorted(set().union(*(r.keys() for r in rows))-{"at","time","cores"})
        try:
            with open(path,"w",encoding="utf-8-sig",newline="") as f:
                writer=csv.writer(f)
                writer.writerow(["timestamp_utc",*keys])
                for sample in rows:
                    writer.writerow([sample["at"],*[sample.get(k) for k in keys]])
        except OSError as exc:
            notice(self,"CSV",str(exc))

class SensorView(QDialog):
    """Review full ring statistics and individual logical processor activity."""
    def __init__(self,window):
        super().__init__(window)
        t=window.t
        self.win=window
        self.setWindowTitle(t("传感器详情","Sensor details"))
        self.resize(810,650)
        box=QVBoxLayout(self)
        box.setContentsMargins(20,18,20,18)
        box.setSpacing(12)
        self.title=label("","section")
        self.tab=select([(t("全部传感器","All sensors"),0),(t("逻辑处理器","Logical CPUs"),1)])
        box.addLayout(row(self.title,None,self.tab))
        self.table=Grid([t("指标","Sensor"),t("当前","Current"),t("最低","Min"),
                         t("平均","Mean"),t("最高","Max"),t("样本数","Samples")])
        box.addWidget(self.table)
        box.addWidget(label(t("按当前目标最近 300 个样本统计。限制事件以 0 / 1 表示，均值为触发比例。",
                             "Last 300 samples for this target. The mean of a 0/1 flag is the fraction active."),"small",True))
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.update_data)
        self.timer.start(1000)
        self.tab.currentIndexChanged.connect(self.update_data)
        self.update_data()

    def update_data(self):
        rows=self.win.timeline.snapshot()["samples"]
        if not rows:
            return
        self.title.setText(self.win.target.currentText()+"    "+rows[-1].get("time",""))
        t=self.win.t
        metrics={"cpu_pct":"CPU %","busy_core_pct":t("最忙逻辑处理器 %","Busiest core %"),
                 "gpu_pct":"GPU %","memory_active_pct":t("显存活动 %","VRAM active %"),
                 "ram_mib":"RAM MiB","vram_mib":"VRAM MiB","swap_mib":"Swap MiB",
                 "rx_mb_s":"PCIe RX MB/s","tx_mb_s":"PCIe TX MB/s","pcie_gen":"PCIe Gen",
                 "pcie_width":t("PCIe 通道数","PCIe width"),"sm_mhz":"SM MHz",
                 "power_w":t("显卡功耗 W","Power W"),"temp_c":t("温度 °C","Temperature °C"),
                 "power_cap":t("功耗限制","Power cap"),"thermal":t("温控限制","Thermal limit"),
                 "power_brake":t("外部功率限制","Power brake")}
        if self.tab.currentData()==1:
            rows=[r.get("cores",{}) for r in rows]
            keys=sorted(set().union(*(row.keys() for row in rows)),key=lambda k:int(k[3:]))
            metrics={k:k.upper()+" %" for k in keys}
        display=[]
        for key,title in metrics.items():
            values=[r[key] for r in rows if observer.finite(r.get(key))]
            fields=(rows[-1].get(key),min(values),mean(values),max(values)) if values else [None]*4
            display.append([title,*[number(v,2) for v in fields],len(values)])
        scroll=self.table.verticalScrollBar()
        offset=scroll.value()
        self.table.fill(display)
        scroll.setValue(offset)

class HistoryView(QDialog):
    def __init__(self,win,path,points):
        from PySide6.QtWidgets import QSlider
        super().__init__(win)
        t=win.t
        self.points=points
        self.t=t
        self.setWindowTitle(t("历史采样","Recorded samples"))
        self.resize(min(1060,self.screen().availableGeometry().width()-50),
                    min(760,self.screen().availableGeometry().height()-75))
        box=QVBoxLayout(self)
        box.setContentsMargins(22,18,22,18)
        box.setSpacing(14)
        self.span=select([(t("全部","All"),len(points)),("120",120),("60",60),("30",30)])
        self.span.currentIndexChanged.connect(self.window_changed)
        box.addLayout(row(label(t("历史回看","History"),"hero"),
                          label(t("离线","Offline"),"pill"),None,label(t("点数","Points"),"caption"),self.span))
        self.info=label(path.name,"caption",True)
        self.period=label("","caption")
        box.addLayout(row((self.info,1),self.period))
        area=QGridLayout()
        area.setSpacing(12)
        self.plots=[]
        for i,(name,keys,cap) in enumerate((
            (t("负载 · %","Load · %"),[("cpu_pct",MINT,"CPU"),("gpu_pct",BLUE,"GPU")],100),
            (t("内存 · %","Memory · %"),[("ram_pct",PURPLE,"RAM"),("vram_pct",GOLD,"VRAM")],100),
            (t("功耗 · W","Power · W"),[("power_w",MINT,"GPU")],None),
            ("PCIe · MB/s",[("rx_mb_s",BLUE,"RX"),("tx_mb_s",PURPLE,"TX")],None))):
            w,v=frame(gap=10,pad=14)
            v.addLayout(row(label(name,"section"),None,*[legend(c,l) for k,c,l in keys]))
            plot=Plot([(k,c) for k,c,_ in keys],cap)
            self.plots.append(plot)
            v.addWidget(plot,1)
            area.addWidget(w,i//2,i%2)
        box.addLayout(area,1)
        self.slider=QSlider(Qt.Horizontal)
        self.slider.valueChanged.connect(self.repaint_plots)
        box.addWidget(self.slider)
        dropped=sum(int(row.get(key,0)) for row in points for key in ("rx_mb_s_invalid","tx_mb_s_invalid"))
        if dropped:
            box.addWidget(label(t(f"已忽略 {dropped} 个超过链路上限的 PCIe 读数。原始文件未修改。",
                                  f"PCIe readings above the limit excluded: {dropped}. The source is unchanged."),"small",True))
        box.addWidget(label(t("按采样顺序绘图，横向间隔不代表实际时长。可选择点数并拖动滑块。",
                              "Sample order, not elapsed time. Choose a window size and drag the slider."),"small",True))
        self.window_changed()

    def window_changed(self,*args):
        self.slider.setRange(0,max(0,len(self.points)-self.span.currentData()))
        self.slider.setEnabled(self.slider.maximum()>0)
        self.repaint_plots()

    def repaint_plots(self,*args):
        start=self.slider.value()
        subset=self.points[start:start+self.span.currentData()]
        for plot in self.plots:
            plot.samples=subset
            plot.update()
        self.period.setText(f'{start+1}–{start+len(subset)} / {len(self.points)}    {subset[0]["time"]} – {subset[-1]["time"]}')
