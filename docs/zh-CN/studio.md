# InferFit Studio 桌面应用

[文档目录](README.md) · [English](../en/studio.md)

## Windows 免安装运行

在 Windows 10 / 11 x64 解压 Windows 版 ZIP，双击 InferFit.exe。不需要安装 Python、Qt 或 Linux 子系统。单独复制 EXE 也可启动。首次启动会在临时目录展开运行库。账号密码登录已内置。使用公钥模式仍需系统 OpenSSH 客户端。模型和驱动需单独准备。

程序启动时不会连接服务器、扫描磁盘、监听 HTTP 或开始跑分。右上角可切换简体中文和 English。点击左侧导航进入监控、测试、服务器、模型库、提供商或本地 API。个人设置默认保存在 Windows 的 %LOCALAPPDATA%\InferFit 或 Linux 的 ~/.local/share/inferfit。

```powershell
.\InferFit.exe --lang zh-CN
.\InferFit.exe --sign-in
.\InferFit.exe --sign-in --profile .\profile.local.json
.\InferFit.exe --profile .\profile.local.json
.\InferFit.exe --data-dir .\my-workspace
```

同一数据目录仅允许一个窗口。--profile 会关联档案并预选 SSH 服务器，程序不复制身份文件。--data-dir 可切换独立工作区。密钥的 Windows 加密副本只适合当前系统用户，迁移到另一台电脑后请重新输入。

## 管理多台服务器

1. 在「服务器 → 添加服务器 → 账号密码」输入 IP 或域名、Linux 用户名和登录密码，点击「登录并保存」。端口默认 22，名称可留空。登录后自动识别主机名、CPU 和核心数。使用公钥时请切换到 SSH 公钥，或直接导入[现有档案](configuration.md)。「预检」不连接服务器，「测试连接」会验证身份。
2. 在列表选择服务器，或在窗口顶部切换目标。切换时旧采样会停止并清空，不会自动开始新任务。
3. 编辑关联档案时生成单独的托管副本，保留原文件。重启权限不会自动转移到修改过的连接。移除只解除关联，档案文件仍保留。
4. 在“性能测试”中先预检再启动。线程与专家调度测试会重启 Strata，必须预留维护窗口。结果和本地任务日志保存在工作区的 results 和 logs 中。

## 账号密码

只在应用中输入密码。首次连接没有可信记录时，先用可信控制台核对指纹再确认。指纹不一致时停止连接。登录仅支持服务器已开启的 SSH 密码方式，不会修改服务端配置。仅支持密钥或需要多重验证的服务器请使用合适的其他登录方式。远端测试仍需要 Linux 和 Python 3.10+。

默认只在当前会话使用密码。勾选记住密码时用 Windows 当前用户 DPAPI 加密，绑定到档案、主机、端口、账号和主机指纹。取消勾选并重新登录可移除保存的密码。密码不写入档案 JSON、命令行或测试结果。--sign-in 可直接打开密码窗口，配合 --profile 预填已有账号，不会自动登录。

## 监控与回看

选择 1、2 或 5 秒间隔后点击“开始监控”。图表显示最近 120 个点，传感器窗口和 CSV 最多保留最近 300 个点。按采样顺序绘图，悬停查看时间和值。间隔不包含读取传感器所耗时间。暂停不会清空当前曲线。显卡默认使用第一个可识别的 NVIDIA 设备。NVML 不可用时尝试 nvidia-smi，缺失指标显示横线。Windows EXE 使用 psutil 补充逻辑 CPU 数据。

“历史”打开包含时间序列的 InferFit 结果 ZIP、results.json、监控 JSONL 或导出的 CSV。可选择全部、120、60 或 30 个点并拖动时间窗口。文件上限 32 MiB，最多 30,000 个点。超过理论链路速率的 PCIe 值会形成缺口，源文件保留。历史回看不会替换实时 API 的数据。

命令行版本可独立采样。下面的命令均会读取实际设备信息，第二条还会通过 SSH 发送临时采样程序。二者都不发送模型请求。

```shell
python -X utf8 InferFit-Auto.pyz monitor --local --interval 2 --samples 30 --out local.jsonl
python -X utf8 InferFit-Auto.pyz monitor --profile profile.local.json --interval 1 --samples 60 --out remote.jsonl
```

## Linux 和源码方式

使用 Python 3.10+ 并安装可选 GUI 依赖后，可在图形会话运行 Qt 控制台。SSH 调度需使用构建后的 PYZ。

```sh
python -m pip install ".[studio]"
python -X utf8 build.py
python -X utf8 dist/InferFit-v0.10.2/InferFit-Auto.pyz studio --lang en
```

旧版 desktop 入口继续提供轻量 Tk 界面。它不包含新版监控和 API 页面。若仅需离线分析或 SSH 命令行，无需安装 Qt。
