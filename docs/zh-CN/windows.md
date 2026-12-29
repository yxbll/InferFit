# Windows 与 Linux 本机测试

[文档目录](README.md) · [English](../en/windows.md)

Windows 免安装用户请打开 [Studio 指南](studio.md)。以下为 Python 运行包和旧版 Tk 界面。

## 打开轻量控制台

Windows 解压运行包后双击 InferFit.cmd，或使用下方第一条命令。Linux 图形环境也可运行。需要 Python 3.10+ 和 Tk，命令行模式无需 Tk。界面右上角可切换简体中文和英语。

```shell
python -X utf8 InferFit-Auto.pyz desktop --lang zh-CN
python -X utf8 InferFit-Auto.pyz desktop --lang en --profile profile.local.json
```

不提供档案时默认选本机，传入 --profile 时预选 SSH。窗口顶部显示本机平台及名称，远程确认框显示 SSH 目标。选择预检不会运行性能测试。确认运行后，请等待任务完成。打开结果目录可查看本机 HTML 或远程 ZIP。若无法启动界面，改用下面的命令行。

## 本机模式

本机推理只访问 127.0.0.1，不需要 SSH。需先自行启动兼容 /v1/models、流式 /v1/chat/completions 和 SSE [DONE] 的服务。单模型时可省略 --model。Local.cmd 使用同一入口，默认仅预览。

```shell
python -X utf8 InferFit-Auto.pyz local auto --port 8080 --dry-run
python -X utf8 InferFit-Auto.pyz local scan --run
python -X utf8 InferFit-Auto.pyz local memory --run
python -X utf8 InferFit-Auto.pyz local auto --port 8080 --quick --run --lang zh-CN
python -X utf8 InferFit-Auto.pyz local auto --port 8080 --model my-model --full --run --lang en
```

- scan 读取 CPU、内存和可检测的 NVIDIA 卡，不调用模型。
- memory 做单线程 64 MiB 缓冲区复制，临时使用约 128 MiB，预热一次后测五次。它不能测量多通道峰值。完整内存带宽测试见[Linux 内存内核](memory.md)。
- auto 默认快速计划，每次使用新轮次，不额外做内存复制。要续测时显式指定相同的 --series，并指定新的输出目录。--out 只能指向尚不存在的目录。CPU 推理端点也可测量。未检测到唯一 NVIDIA 卡时不归属具体 GPU 读数。
- 设置了 INFERFIT_PROFILE 时，本机会核对主机名，其他主机的档案会被拒绝。不要将远端档案作为本机配置。

## 系统指标与构建

Windows 使用 [GetSystemTimes](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getsystemtimes) 计算整体 CPU 活动率，用 [GlobalMemoryStatusEx](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/ns-sysinfoapi-memorystatusex) 读取物理内存。Windows 不推断单核心负载、交换空间或 EDAC 通道。Linux 继续使用 /proc 和 sysfs。显卡采样优先使用 NVML，缺失读数以横线表示。

从源码构建请在仓库根目录执行。第二条运行离线检查和本机回环模拟服务，不调用真实模型。

```powershell
.\windows\build.ps1
.\windows\tests\smoke.ps1
```

版本目录下的 CMD 与 PYZ 要放在一起。Run.cmd、CPU.cmd、Memory.cmd、Tune.cmd、Experts.cmd 仍是 SSH 入口，后两项会重启服务。
