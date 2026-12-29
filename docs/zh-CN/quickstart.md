# 快速开始

[文档目录](README.md) · [English](../en/quickstart.md)

Windows 免安装用户请直接运行 InferFit.exe。详见 [Studio 桌面应用](studio.md) 和 [API 与模型发现](api.md)。以下说明适用于跨平台 Python 包。

要求 Python 3.10+。运行包内含 InferFit-Auto.pyz、八个 Windows 启动器和配置示例。源码用户先在项目根目录运行 python -X utf8 build.py，再进入 dist 下的运行目录。

## 选择运行目标和语言

[桌面控制台与本机测试](windows.md) 可在 Windows 或 Linux 上运行。用 --lang zh-CN 或 --lang en 选择语言，默认简体中文。也可设置 INFERFIT_LANG。界面语言不会改变固定测速提示词或 JSON 字段。主报告支持离线切换语言。旧版 GGUF 对照面板按导出时的语言生成。底层异常与原始设备名称保留原文。

```shell
python -X utf8 InferFit-Auto.pyz desktop --lang en
python -X utf8 InferFit-Auto.pyz local auto --dry-run
```

## 离线分析

已有报告可直接解压查看 report.html。重建报告时，以下四行按输入类型选一条。输出目录必须尚不存在，内存测试使用解压后的 memory.json。

```shell
python -X utf8 InferFit-Auto.pyz --analyze results.zip --out report-auto
python -X utf8 InferFit-Auto.pyz memory --analyze memory.json --out report-memory
python -X utf8 InferFit-Auto.pyz tune --analyze tuning.zip --out report-threads
python -X utf8 InferFit-Auto.pyz experts --analyze experts.zip --out report-experts
```

## 远程实测

将 profile.example.json 复制到运行目录并命名为 profile.local.json。按配置指南编辑副本。Python 客户端的公钥模式需有系统 OpenSSH，服务器需有 Python 3.10+。先做离线检查，命令不会连接服务器。

```shell
python -X utf8 InferFit-Auto.pyz remote auto --quick --profile profile.local.json --dry-run
```

确认目标后，去掉 --dry-run 启动常规测试。模式可选 auto、cpu、memory、tune、experts。Windows 也可在运行目录双击 Run.cmd、CPU.cmd、Memory.cmd、Tune.cmd 或 Experts.cmd。结果 ZIP 写入当前目录。后两项需要显式允许重启，务必先阅读相应实验说明。

## 在 Linux 直接运行

只将 profile.local.json 的 target 部分带到服务器，外层保留 target 键。不要复制客户端 SSH 配置或私钥。在当前终端设置环境变量后，以下示例会向模型服务发出真实请求。

```sh
export INFERFIT_PROFILE="$PWD/target.local.json"
python3 InferFit-Auto.pyz --quick
```

不带参数时只显示帮助。查看用法请加 --help。离线分析前可清除 INFERFIT_PROFILE，避免依赖失效的本机配置。
