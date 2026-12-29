# GGUF 容量与独立跑分

[文档目录](README.md) · [English](../en/gguf.md)

在仓库根目录运行。第一条命令只计算预算，第二条需要已有单文件 GGUF。

```sh
python3 -m inferfit plan --weights 20 --ram 120 --vram 16 --kv 2 --reserve 2
python3 -m inferfit plan --model ./model.gguf --ctx 8192 --ram 120 --vram 16
```

示例的 16 GiB 可用显存扣除 KV 和预留后能容纳 12 GiB 权重。20 GiB 的权重至少还需 8 GiB 主存。--ctx 假设单序列、FP16 KV 和全注意力。分片或不支持的结构请用 --weights 与 --kv 手动规划。容量估算无法预测速度。

## 独立跑分与续测

Linux 上自行准备兼容的 llama-bench 和模型。先预览路径与任务，再运行实测。多卡时核对 --device 和 --sensor 的对应关系，卡号标签本身不选设备。

```sh
python3 -m inferfit run ./model.gguf --host lab --card A --layers 0,12,99 --dry-run
python3 -m inferfit run ./model.gguf --host lab --card A --layers 0,12,99 --depths 0,2048 --repeats 5
python3 -m inferfit report --target 40
```

默认目录 inferfit-results 下保存 bench.sqlite 和 report.html。重复命令可续测，--retry-failed 重试失败项，--series 区分配置。深度 0 测 PP512 和 TG128，非零深度测预填充后的 TG128。请求卸载层数与实际结果可能不同，请核查日志。

## 跨设备对比

批次由 [INFERFIT_LAB](configuration.md) 指定。换卡时固定模型、软件版本和主机，换主机时使用同一张卡。测试前后各复测一次基准配置。合并前停止写入，只使用可信数据库。

```sh
python3 -m inferfit merge first.sqlite second.sqlite --db combined.sqlite
python3 -m inferfit report --db combined.sqlite --out combined.html
```

SQLite 可能包含路径、命令和硬件信息。分享前检查原始文件和报告。
