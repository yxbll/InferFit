# 内存带宽与延迟

[文档目录](README.md) · [English](../en/memory.md)

在 Windows 运行 Memory.cmd，或在 Linux 设置 INFERFIT_PROFILE 后运行以下命令。需要 GCC、OpenMP、AVX2 和 FMA。程序在临时目录编译内核，不修改 BIOS 或内核设置。

```sh
python3 InferFit-Auto.pyz memory
```

每组开始前需要至少 4 GiB 可用内存，若检测到 GPU 忙碌也会暂停。测试占用最多 768 MiB 数组，最高 36 个逻辑 CPU，可能影响并行任务。

## 方法

三个数组每个分别为 192、256 MiB，两轮分别递增和递减线程数。线程候选为 1、2、4、6、8、12、16、18、24、36，跳过超过可用逻辑 CPU 数的档位。优先分配独立物理核心。每档预热后七轮，每轮遍历两次，按有效字节计算连续读、非临时写、复制和 Triad。复制包含一读一写，Triad 包含两读一写。随机延迟使用依赖指针链，含地址转换开销。

EDAC 按内存控制器和通道号识别拓扑。固件配置速率来自 udev 的 SMBIOS 记录，不能代替实时测频。对照值可在档案设置。未取得逐通道计数时，不判断各通道流量是否均衡。该基准不运行模型。

## 报告

结果 ZIP 含 report.html 和 memory.json。Linux 备份位于工作目录的 memory-时间戳子目录。离线分析使用解压出的 JSON。

- [Linux EDAC](https://docs.kernel.org/driver-api/edac.html)
- [STREAM 有效字节计算](https://www.cs.virginia.edu/~mccalpin/papers/bandwidth/node2.html)
