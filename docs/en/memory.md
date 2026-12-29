# Memory bandwidth and latency

[All guides](README.md) · [简体中文](../zh-CN/memory.md)

Use Memory.cmd on Windows. For direct Linux runs, set INFERFIT_PROFILE first. The test needs GCC, OpenMP, AVX2 and FMA. It compiles in a temporary directory and leaves BIOS and kernel settings unchanged.

```sh
python3 InferFit-Auto.pyz memory
```

Each pass requires at least 4 GiB available and pauses if the GPU is busy. Arrays use up to 768 MiB and the test can occupy up to 36 logical CPUs. Avoid other workloads.

## Method

Each of three arrays occupies 192 MiB in the ascending pass and 256 MiB in the descending pass. Counts are 1, 2, 4, 6, 8, 12, 16, 18, 24 and 36, skipping unavailable counts and using separate physical cores first. Seven timed runs follow warmup at each count, with two sweeps per run. Payload rates cover reads, non-temporal writes, copy (one read and one write) and triad (two reads and one write). Dependent pointer chasing includes translation overhead.

EDAC identifies controller and channel pairs. The udev SMBIOS rate is a firmware setting. You can add a comparison rate in the profile. Channel balance needs individual traffic counters. No model runs during this test.

## Results

The archive contains report.html and memory.json. Linux backups live in timestamped memory-* folders under the work directory. Use the extracted JSON for offline analysis.

- [Linux EDAC](https://docs.kernel.org/driver-api/edac.html)
- [STREAM byte accounting](https://www.cs.virginia.edu/~mccalpin/papers/bandwidth/node2.html)
