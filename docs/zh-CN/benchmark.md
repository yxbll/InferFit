# 常规推理基准

[文档目录](README.md) · [English](../en/benchmark.md)

Windows 和 Linux 本机使用 local auto --run，默认快速计划。Run.cmd 用于 SSH 远程完整测试。Linux 先按配置指南设置 INFERFIT_PROFILE，再从运行包目录选择一条命令。

```sh
python3 -u InferFit-Auto.pyz --quick
python3 -u InferFit-Auto.pyz --series baseline
python3 -u InferFit-Auto.pyz --series other-offload
```

端点须在目标机的 127.0.0.1 上提供 /v1/models 和 /v1/chat/completions，支持 SSE 和 [DONE]。默认使用配置中的端口与模型，命令行可用 --port 和 --model 显式指定。无需修改后端或重启模型。更换同名权重、设备或后端参数后用新的 --series，避免复用旧进度。

快速计划测 2K、4K 各三轮，输出 128 token。完整计划为短提示三轮，输出 128 token；2K 至 32K 五档各五轮，输出 512 token。单并发、温度 0，排除预热、校准、计数不足和输入偏差超过 5% 的长提示轮次。

## 自定义推理

在 Studio 的「性能测试 → 任务 → 自定义推理」设置端口、模型 ID、输出上限（1–32768）、每档次数（1–20）、温度（0–2）及是否预热。也可以用 InferFit.exe --custom 直接进入。先点击「仅预检」查看实际目标与总轮数，确认后才会发送请求，不会重启模型服务。

- 按长度生成：输入 1–8 个不同的长度，用逗号分隔，例如 512, 2K, 8K。1K 表示 1024 token，每档 128–262144 token，请按模型容量留足输出余量。程序单独校准，以服务端返回的计数为准。合成输入误差须在 ±5% 内，输出应达到上限。
- 自填提示词：按原文重复发送，不填目标长度，接受正常提前停止，统计实际输入与输出。服务可能复用缓存。请输入非敏感内容，所选服务可能按其自身策略记录请求。
- 自定义测试每次重新测量。所有请求顺序执行，预热和校准不计入正式轮次。程序不将原文或回复写入报告，无法核实原文一致性，因此不自动比较两份自填提示词报告。

命令行可新建 plan.local.json。用下面的配置进行三档测试。要使用自己的文本，将 inputs 项替换为 prompt 字符串。port 和 model 为可选的单次覆盖。

```json
{"inputs":"2K, 4K, 8K","output":512,"repeats":3,"temperature":0,"warmup":true}
```

```shell
python -X utf8 InferFit-Auto.pyz local auto --custom plan.local.json --dry-run
python -X utf8 InferFit-Auto.pyz local auto --custom plan.local.json --run
python -X utf8 InferFit-Auto.pyz remote auto --profile profile.local.json --custom plan.local.json --dry-run
```

## 结果

结果包含 report.html 和 results.json。远端备份在工作目录的 auto-v05/InferFit-results.zip。下一次测试前请另存结果。归档包含模型标识、硬件、主板、驱动、端口与时间，分享前先检查。

```shell
python -X utf8 InferFit-Auto.pyz --analyze new.zip --baseline old.zip --out comparison
```

历史基线对比要求相同计划和模型 ID 末段。模型别名相同无法证明权重相同。首段包含推理文字；端到端速度从发出请求计至最后一段文本；解码速度来自后端计时。首段前包含排队和预处理，不能直接等同于后端预填充时间。

## 采样解读

单张 NVIDIA 显卡用 NVML 采样，失败时尝试 nvidia-smi。Linux CPU 数据来自 /proc/stat，Windows 使用系统总计时。整机采样包含后台进程。每轮每指标至少三个读数，跨越首段边界的点排除，先取轮内中位数或事件占比，再取轮间中位数。每项至少三轮且过半触发才提示。缺失值不按零处理。

提示阈值包括 CPU 85%、最忙逻辑 CPU 95%、GPU 活动率 90%、显存活动率 85%、功耗限制 25%、温控或功率制动 1%、PCIe 单向理论吞吐 75%。超过链路理论上限的读数保留原始值，分析时排除。独立内存复制基准可用 --no-copy 跳过。
