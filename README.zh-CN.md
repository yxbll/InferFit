# InferFit Studio

**简体中文 · [English](README.md)**　|　[下载 Windows x64 免安装版](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2-windows-x64.zip) · [v0.10.2 Beta](https://github.com/yxbll/InferFit/releases/tag/v0.10.2-beta) · [中文文档](docs/zh-CN/README.md)

**本地大模型响应慢，时间花在哪儿？** InferFit 分开测量首段等待、解码速度和请求总耗时。你可以在本机或通过 SSH 连接 Linux 主机，对照 CPU、GPU、内存和 PCIe 曲线分析性能。

![InferFit Studio 实时监控页面，展示 CPU、GPU、内存、显存、温度、功耗与 PCIe 的脱敏实测数据](docs/images/monitor-zh-CN.png)

*这张暂停中的监控截图展示了一次真实推理测试的 120 个采样点。时间从首次采样算起，主机、硬件和模型标识均已隐藏。实际表现取决于工作负载。*

## 三步开始

1. **打开应用。** 解压 [Windows 免安装包](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2-windows-x64.zip)，双击 `InferFit.exe`。已内置 Python 和 Qt。当前 Beta 未进行代码签名。打开后默认空闲，右上角可切换语言。
2. **选择目标。** 选「本机」，或在「服务器」添加 Linux 主机。「开始监控」只读取传感器，不发送推理请求。已有采样文件可以直接在「历史」中回看。
3. **运行对照测试。** 先启动兼容的模型服务，进入「性能测试 → 自定义推理」。输入长度填 `2K, 4K, 8K`，输出上限 512，每档 3 次。「仅预检」可离线核对计划。「开始测试」会发送 9 次正式请求，预热与校准另计。

[桌面操作指南](docs/zh-CN/studio.md) · [SSH 档案](docs/zh-CN/configuration.md) · [测试方法](docs/zh-CN/benchmark.md) · [查看报告](docs/zh-CN/quickstart.md)

## 区分等待和生成

![自定义推理预检，输入三个档位，输出上限 512 token，共九次正式请求](docs/images/custom-zh-CN.png)

长提示变慢时，先对照「首段等待」和「解码速度」。首段前的时间包含排队和输入处理。解码速度优先使用服务端计时，端到端速度还包括等待时间。比较两台机器时，建议固定模型、量化、输出长度与并发数。

选择「自填提示词」可以重复发送真实问题。模型正常提前答完时按实际长度计分。InferFit 的基准报告不保存提示词及回答正文，模型服务自身可能另有日志策略。

## 从历史曲线读出变化

[![历史回看，展示脱敏后的 CPU、GPU、内存、功耗和 PCIe 实测曲线](docs/images/history-zh-CN.png)](docs/images/history-zh-CN.png)

完整记录共有 407 个采样点。GPU 活动率持续较高，CPU 曲线出现六次明显上升。程序已排除一个超过链路上限的 PCIe 读数。图中横向间隔按采样顺序排列，能帮助选出值得复查的时间段，但不能单独证明瓶颈原因。

## 查找模型，连接提供商

打开「模型库 → 扫描本机」，分别查看回环服务列出的模型和磁盘上的权重文件。磁盘上存在文件，不代表服务已加载模型。

<details>
<summary>查看自定义提供商表单</summary>

![自定义模型提供商配置界面，未填写密钥和模型信息](docs/images/provider-zh-CN.png)

</details>

支持 OpenAI Chat Completions、Anthropic Messages、Gemini 和 Ollama。[本地 API](docs/zh-CN/api.md) 只监听回环地址，需要会话令牌，启动后默认只读。开启对话转发须单独确认，外部调用可能计费。

## 平台与功能范围

| 任务 | 使用条件 |
| --- | --- |
| [桌面与本机测试](docs/zh-CN/windows.md) | Windows x64 免安装版，或 Windows、Linux 上的 Python 3.10+。Qt 界面需要图形桌面。 |
| [推理基准](docs/zh-CN/benchmark.md) | 目标主机已有 `/v1/models`、流式 `/v1/chat/completions` 和 token 计数。显卡指标取决于驱动。 |
| [硬件监控](docs/zh-CN/studio.md) | Windows 和 Linux 均可使用。NVIDIA 读数来自 NVML 或 nvidia-smi，缺失指标显示横线。 |
| [GGUF 容量规划](docs/zh-CN/gguf.md) 与 [CPU 对比](docs/zh-CN/cpu.md) | 可按大小或 GGUF 元数据做估算。实测需自行准备兼容的 llama-bench 和权重。 |
| [完整内存测试](docs/zh-CN/memory.md) | Linux x86-64、AVX2、FMA、GCC 和 OpenMP。Windows 支持本机单线程内存复制。 |
| [线程扫描](docs/zh-CN/threads.md) 与 [专家调度](docs/zh-CN/experts.md) | 实验功能，仅适用于匹配的 Strata dsv41 部署。测试会多次重启服务，须安排维护窗口。 |

发行包不含模型权重、API 凭据、真实服务器档案或推理引擎。

## 从源码构建或使用命令行

可以直接下载 [Python 跨平台运行包](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2.zip)，也可以在仓库根目录执行以下命令。它们不连接测试服务器，也不会启动跑分。

```sh
python -X utf8 build.py
python -X utf8 dist/InferFit-v0.10.2/InferFit-Auto.pyz --lang zh-CN --help
python -X utf8 dist/InferFit-v0.10.2/InferFit-Auto.pyz local auto --dry-run --lang zh-CN
```

**Beta 下载**　[Windows 免安装版](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2-windows-x64.zip) · [Python 运行包](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2.zip) · [源码包](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2-source.zip) · [SHA-256 校验值](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/SHA256SUMS.txt)

请将连接档案、密钥、日志和硬件报告留在本机。分享截图前请检查主机名、模型 ID 和路径。敏感问题请按[安全说明](SECURITY.md)私下报告。

[开发文档](docs/zh-CN/development.md) · [Windows 构建](windows/README.md) · [参与开发](CONTRIBUTING.md) · [版本说明](CHANGELOG.md) · [Apache-2.0](LICENSE) · [第三方组件](THIRD_PARTY.md)
