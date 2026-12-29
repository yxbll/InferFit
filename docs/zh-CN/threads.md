# Strata CPU 专家线程扫描

[文档目录](README.md) · [English](../en/threads.md)

此功能用于已部署的 Strata dsv41，要求用户级 systemd 服务、ss、单张 NVIDIA GPU、固定配置文件和可读取的启动日志。先阅读配置指南。请留出维护窗口，服务在每次重新加载期间不可用。

Windows 运行 Tune.cmd。Linux 设置 INFERFIT_PROFILE 后执行

```sh
python3 InferFit-Auto.pyz tune --run
```

## 兼容性

服务启动命令必须符合以下结构，尖括号由档案配置提供。原始 args 与 args_written 必须一致，不能已有自定义 user_args 或显式 --cpu-threads。初始引擎专家线程数须与物理核数相等，日志须报告生效线程数。服务要支持 /health 和常规推理基准的本地 API。

```text
<terminal>/.venv/bin/python <terminal>/serve/server.py --engine strata --config <terminal>/<config_name> --port <port>
```

## 结果判读

按 thread_order 测原服务和各候选，最后恢复原配置再测。每档预热 32 token，正式三轮约 2K 输入、128 输出，温度 0。高于物理核数时启用 SMT，成绩包括线程调度变化。按重载后各档的解码中位数排名。新值要比两组默认中位数都快 3% 以上、三次均超过对应基线均值、默认组漂移不超过 3% 且无并列，才建议复核。推荐不自动写入原服务。

## 中断与恢复

独立用户任务会在工作目录的 v07.随机编号下写 trial.log、临时配置和 result/InferFit-tuning.zip。掉线后任务可以继续。不要在未核对进度时重复启动。程序使用运行期服务覆盖和临时配置副本，退出时尝试恢复。若中断，核对日志、原服务状态与 DropInPaths，并确认 /health 返回预期模型且 loaded 为真。不要删除无关的服务覆盖文件。
