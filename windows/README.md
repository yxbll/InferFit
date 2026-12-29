# InferFit Studio 0.10.2 · Windows x64

[桌面指南](../docs/zh-CN/studio.md) · [Desktop guide](../docs/en/studio.md) · [本地 API](../docs/zh-CN/api.md) · [Local API](../docs/en/api.md)

| Launcher | 中文 | English |
| --- | --- | --- |
| InferFit.exe | Windows 免安装桌面应用 | Standalone Windows desktop |
| Studio.cmd | 有 EXE 时直接启动，否则需要 PySide6 | Use the EXE if present, otherwise PySide6 |
| InferFit.cmd | 旧版 Tk 桌面入口 | Lightweight Tk fallback |
| Local.cmd | 本机预检，加 --run 执行 | Local preview, add --run to execute |
| Run.cmd | SSH 推理测试 | SSH inference benchmark |
| CPU.cmd / Memory.cmd | 远端纯 CPU 推理与内存带宽 | Remote CPU inference and memory bandwidth |
| Tune.cmd / Experts.cmd | 远端调优，会重启服务 | Remote sweeps with service restarts |

## Build · 构建

在仓库根目录使用 64 位 Windows Python。源码运行和打包时才需要 Python。单文件 EXE 不要求用户另装 Python。

Use 64-bit Python on Windows at the repository root. End users of the EXE do not need a separate Python installation.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r windows/requirements.txt
.\windows\portable.ps1 -Python .\.venv\Scripts\python.exe
```

[打包脚本 / Packager](portable.py) · [离线验证 / Smoke tests](tests/smoke.ps1) · [系统接口 / Platform API](../inferfit/platforms.py)

Qt for Python and Shiboken use the LGPL v3 option. See [LGPL](licenses/LGPL-3.0-only.txt), [GPL](licenses/GPL-3.0-only.txt) and the notices in the Windows archive. To rebuild with compatible replacement libraries, install them in your build environment before running the packager.
