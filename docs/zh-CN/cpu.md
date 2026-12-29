# 纯 CPU 推理对比

[文档目录](README.md) · [English](../en/cpu.md)

在两台 Linux 主机准备相同的单文件 GGUF 和同一份可信的纯 CPU 版 llama-bench。到每台主机用户目录下的 work_dir 里新建 cpu082 子目录，在里面放置一份 .gguf 和有执行权限的 llama-bench。发布包不附带模型及推理程序。所选程序必须兼容两颗 CPU。若使用独立 OpenMP 环境，程序支持 work_dir 下的 toolchain/usr/lib/x86_64-linux-gnu/libgomp.so.1。

在两份[连接档案](configuration.md)里填写 hostname、cpu、physical_cores 和 logical_cpus。无需模型服务或显卡。程序按物理核心优先排列逻辑 CPU，通过 taskset 限定可用 CPU 集合。分别测 6 线程、12 线程和物理核心数，按可用逻辑 CPU 数截断并去重。测试期间避开其他高负载任务，留足模型与运行缓冲区空间。

## 远程执行

预检只验证客户端配置。CPU.cmd 使用 profile.local.json 对单台机器运行。双机测试可用下面两份私有档案，分别保存结果。

```sh
python -X utf8 InferFit-Auto.pyz remote cpu --profile a.local.json --dry-run
python -X utf8 InferFit-Auto.pyz remote cpu --profile a.local.json --out first
python -X utf8 InferFit-Auto.pyz remote cpu --profile b.local.json --out second
```

## 离线比较

把 A.zip 和 B.zip 换为两次返回的文件路径，也可使用解压后的 cpu.json。请指定尚不存在的报告目录。

```sh
python -X utf8 InferFit-Auto.pyz cpu --compare A.zip B.zip --out comparison
```

客户端核对模型与推理程序的 SHA-256、CPU 后端、零卸载层数、批量参数和样本数。程序根据原始速度重算中位数，生成 report.html 和 samples.csv。即使可执行文件相同，动态库和处理器实际频率也可能不同。

PP512 测处理 512 个合成输入 token 的速度，TG128 单独从零初始深度测 128 步生成。每档使用 llama-bench 默认预热，再正式测三次。批量与微批量均为 512。本测试不含聊天请求传输时间，不测首段延迟。最佳值仅限本次覆盖的线程档位。目标机在 cpu082 子目录保留 ZIP 和原始样本。对外分享前请检查主机名、CPU 等信息。
