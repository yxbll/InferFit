"""Tk desktop controller. Work is delegated to the same CLI as the launchers."""
import argparse
import os
from pathlib import Path
import platform
import queue
import subprocess
import sys
import threading
import webbrowser
import zipfile
from .i18n import LANG, language_help, text
from . import __version__

LOCAL=("auto","scan","memory")
REMOTE=("auto","memory","tune","experts","cpu")


def arguments(remote,mode,quick,port,model,profile,preview,out):
    if remote:
        if mode not in REMOTE:
            raise ValueError(mode)
        args=["remote",mode,"--profile",str(profile)]
    else:
        if mode not in LOCAL:
            raise ValueError(mode)
        args=["local",mode]
        if mode=="auto":
            args+=["--port",str(int(port))]
            if model.strip():
                args+=["--model",model.strip()]
    if mode=="auto" and quick:
        args.append("--quick")
    elif mode=="auto" and not remote:
        args.append("--full")
    if preview:
        args.append("--dry-run")
    else:
        if not remote:
            args.append("--run")
        args+=["--out",str(out)]
    return args


def child(cmd, folder, events):
    try:
        proc=subprocess.Popen(cmd,cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              text=True,encoding="utf-8",errors="replace",
                              creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        for line in proc.stdout:
            events.put(line)
        events.put(proc.wait())
    except OSError as exc:
        events.put(str(exc)+"\n")
        events.put(2)


def main(argv=None):
    p=argparse.ArgumentParser(description=text("InferFit 桌面控制台","InferFit desktop console"))
    language_help(p)
    p.add_argument("--profile",type=Path,help=text("预选 SSH 档案","Preselect an SSH profile"))
    args=p.parse_args(argv)
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
        root=tk.Tk()
    except (ImportError,RuntimeError,OSError) as exc:
        print(text("桌面环境不可用，请使用命令行。","Desktop unavailable. Use the CLI."),exc,file=sys.stderr)
        return 2
    except Exception as exc:
        if type(exc).__name__!="TclError":
            raise
        print(text("无法打开显示器","Cannot open display"),exc,file=sys.stderr)
        return 2
    program=Path(sys.argv[0]).resolve()
    prefix=[sys.executable,"-X","utf8","-u"]
    if zipfile.is_zipfile(program):
        prefix.append(str(program))
    else:
        prefix+=["-m","inferfit"]
    root.title("InferFit   /   "+__version__)
    root.geometry("790x670")
    root.minsize(660,610)
    bg="#eef3f5"
    ink="#153344"
    teal="#006d62"
    font="Microsoft YaHei UI" if os.name=="nt" else "TkDefaultFont"
    root.configure(bg=bg)
    root.columnconfigure(0,weight=1)
    root.rowconfigure(2,weight=1)
    style=ttk.Style()
    style.theme_use("clam")
    style.configure("TButton",font=(font,10),padding=8,background="#e1ebed",borderwidth=0,foreground=ink)
    style.configure("Go.TButton",font=(font,11,"bold"),background=teal,foreground="white")
    style.map("Go.TButton",background=[("disabled","#889ba1"),("active","#07584d")])
    style.configure("TCombobox",padding=6,arrowsize=15)
    style.configure("TEntry",padding=6)
    bar=tk.Frame(root,bg=ink,padx=24,pady=18)
    bar.grid(row=0,column=0,sticky="ew")
    tk.Label(bar,text="InferFit",fg="white",bg=ink,font=(font,21,"bold")).pack(side="left")
    title=tk.Label(bar,fg="#98e3d0",bg=ink,font=(font,11))
    title.pack(side="left",padx=14)
    lang=ttk.Combobox(bar,values=("简体中文","English"),state="readonly",width=12)
    lang.current(int(LANG.get()=="en"))
    lang.pack(side="right",pady=6)
    form=tk.Frame(root,bg="white",padx=20,pady=15)
    form.grid(row=1,column=0,padx=20,pady=(18,10),sticky="ew")
    form.columnconfigure(1,weight=1)
    events=queue.Queue()
    labels=[]
    busy=False
    active=None
    result=None
    def add(row,widget):
        label=tk.Label(form,fg=ink,bg="white",font=(font,10),anchor="w")
        label.grid(row=row,column=0,sticky="ew",padx=(0,14),pady=6)
        labels.append(label)
        widget.grid(row=row,column=1,columnspan=1 if row==4 else 2,sticky="ew",pady=4)
        return widget
    target=add(0,ttk.Combobox(form,state="readonly"))
    task=add(1,ttk.Combobox(form,state="readonly"))
    port=add(2,ttk.Entry(form))
    port.insert(0,"8080")
    model=add(3,ttk.Entry(form))
    path=add(4,ttk.Entry(form))
    path.insert(0,str((args.profile or Path("profile.local.json")).resolve()))
    def browse():
        file=filedialog.askopenfilename(filetypes=[("JSON","*.json")])
        if file:
            path.delete(0,"end")
            path.insert(0,file)
    browse_button=ttk.Button(form,command=browse)
    browse_button.grid(row=4,column=2,padx=(8,0))
    hint=tk.Label(form,bg="white",fg=teal,wraplength=575,justify="left",font=(font,10))
    hint.grid(row=5,column=0,columnspan=3,sticky="w",pady=6)
    log=tk.Text(root,bg=ink,fg="#d9f4ee",font=("Consolas",10),padx=14,pady=10,
                state="disabled",wrap="word",relief="flat",height=8)
    log.grid(row=2,column=0,sticky="nsew",padx=20,pady=4)
    buttons=tk.Frame(root,bg=bg)
    buttons.grid(row=3,column=0,sticky="ew",padx=20,pady=15)
    def t(zh,en):
        return (zh,en)[lang.current()]
    def write(line):
        log.configure(state="normal")
        log.insert("end",line)
        log.see("end")
        log.configure(state="disabled")
    def start(preview):
        nonlocal busy,active,result
        if busy:
            return
        remote=target.current()==1
        idx=task.current()
        mode=(("auto","auto","memory","tune","experts","cpu") if remote else ("auto","auto","scan","memory"))[idx]
        from datetime import datetime
        out=Path.cwd()/"inferfit-results"/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        try:
            cmd=arguments(remote,mode,idx==0,port.get(),model.get(),path.get(),preview,out)
            if remote:
                from .remote import command
                ssh,_=command(Path(path.get()),mode)
                dest=ssh[-2]
            else:
                dest=platform.node()
            if not preview:
                question=dest+"\n"+task.get()+"\n\n"+hint.cget("text")
                if not messagebox.askokcancel(t("确认测试目标","Confirm target"),question,default="cancel"):
                    return
        except (ValueError,OSError) as exc:
            messagebox.showerror("InferFit",str(exc))
            return
        active=None if preview else out
        busy=True
        refresh()
        write("\n"+dest+"   /   "+task.get()+"\n")
        threading.Thread(target=child,args=(prefix+["--lang",("zh-CN","en")[lang.current()]]+cmd,
                                            Path.cwd(),events),daemon=True).start()
    def poll():
        nonlocal busy,result
        while not events.empty():
            event=events.get_nowait()
            if isinstance(event,str):
                write(event)
            else:
                busy=False
                write((t("完成","Finished") if event==0 else t("未完成，退出码 ","Incomplete, exit ")+str(event))+"\n")
                if active and active.exists():
                    result=active
                refresh()
        root.after(120,poll)
    def reveal():
        if result:
            webbrowser.open(result.resolve().as_uri())
    open_button=ttk.Button(buttons,command=reveal)
    open_button.pack(side="left")
    run_button=ttk.Button(buttons,style="Go.TButton",command=lambda:start(False))
    run_button.pack(side="right")
    preview_button=ttk.Button(buttons,command=lambda:start(True))
    preview_button.pack(side="right",padx=10)
    def refresh(event=None):
        idx=max(0,target.current())
        op=0 if event and event.widget is target else max(0,task.current())
        title.config(text=t("推理与硬件测试","Benchmark console"))
        target.configure(values=(t("本机","Local")+" · "+platform.system()+" · "+platform.node(),t("SSH 远程主机","Remote host · SSH")))
        target.current(idx)
        choices=[t("快速推理 · 2K / 4K","Quick inference · 2K / 4K"),t("完整推理 · 至 32K","Full inference · up to 32K")]
        if idx:
            choices.extend([t("Linux 内存带宽","Linux memory bandwidth"),t("线程扫描","Thread sweep"),t("专家调度","Expert placement"),t("纯 CPU 推理","CPU-only inference")])
        else:
            choices.extend([t("只读设备清单","Device inventory"),t("单线程内存复制","Single-thread memory copy")])
        task.configure(values=choices)
        task.current(op if op<len(choices) else 0)
        for label,name in zip(labels,t(["目标","任务","本机端口","模型 ID（可选）","SSH 配置"],["Target","Task","Local port","Model ID (optional)","SSH profile"])):
            label.configure(text=name)
        for w in (port,model):
            w.configure(state="normal" if not busy and not idx and op<2 else "disabled")
        for w in (path,browse_button):
            w.configure(state="normal" if idx and not busy else "disabled")
        for w in (target,task,lang):
            w.configure(state="disabled" if busy else "readonly")
        browse_button.configure(text=t("浏览","Browse"))
        preview_button.configure(text=t("仅预检","Preview"),state="disabled" if busy else "normal")
        open_button.configure(text=t("打开结果目录","Show results"),state="normal" if result else "disabled")
        run_button.configure(text=t("运行中…","Running…") if busy else t("开始测试","Run test"),state="disabled" if busy else "normal")
        if idx and op in (3,4):
            note=t("此实验会多次重启远端模型服务。请预留维护窗口。","This sweep restarts the remote service several times. Reserve a maintenance window.")
        elif idx and op==5:
            note=t("在 Linux 目标上运行已准备的纯 CPU 版 llama-bench。","Uses CPU-only llama-bench and a GGUF on the Linux host.")
        elif idx:
            note=t("SSH 使用所选档案。预检不连接远端。","SSH uses the selected profile. Preview stays offline.")
        elif op==2:
            note=t("仅读取本机设备信息，不调用模型。","Read local inventory without sending model requests.")
        elif op==3:
            note=t("在此电脑运行 64 MiB 单线程复制测试，临时占用约 128 MiB 内存。","Run a 64 MiB copy test here using about 128 MiB of RAM.")
        else:
            note=t("仅向本机 127.0.0.1 发送请求。需先启动兼容的模型服务。","Requires a running model endpoint at 127.0.0.1 on this computer.")
        hint.configure(text=note)
    def close():
        if busy:
            messagebox.showinfo("InferFit",t("任务运行中。请等待任务结束。","Wait for the running job to finish."))
        else:
            root.destroy()
    for w in (lang,target,task):
        w.bind("<<ComboboxSelected>>",refresh)
    root.protocol("WM_DELETE_WINDOW",close)
    refresh()
    if args.profile:
        target.current(1)
        refresh()
    write(t("就绪。预检不会运行测试。","Ready. Preview does not start a benchmark.")+"\n")
    poll()
    root.mainloop()
    return 0
