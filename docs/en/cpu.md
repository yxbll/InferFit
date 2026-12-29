# CPU inference comparison

[All guides](README.md) · [简体中文](../zh-CN/cpu.md)

Use the same single-file GGUF and the same trusted CPU-only llama-bench executable on both Linux hosts. Under each target account, create a cpu082 directory inside the configured work_dir under the home directory. Put exactly one .gguf and an executable named llama-bench there. The release contains neither weights nor binaries. Choose a build that supports both processors. If you use a private OpenMP runtime, the program recognizes toolchain/usr/lib/x86_64-linux-gnu/libgomp.so.1 under work_dir.

Set hostname, cpu, physical_cores and logical_cpus in each [profile](configuration.md). No model service or GPU is required. The default CPU mode uses taskset to restrict each run to the first N CPUs in physical-core-first order. It measures 6 threads, 12 threads and the physical core count, capping at the available logical count and removing duplicates. Avoid other heavy workloads. Each run needs free memory for the model and runtime buffers.

## Run a pair

Use two local profiles. The dry run validates client settings only. CPU.cmd uses profile.local.json for one host. For two hosts use the packaged client and keep their output directories separate.

```sh
python -X utf8 InferFit-Auto.pyz remote cpu --profile a.local.json --dry-run
python -X utf8 InferFit-Auto.pyz remote cpu --profile a.local.json --out first
python -X utf8 InferFit-Auto.pyz remote cpu --profile b.local.json --out second
```

## Compare offline

Replace A.zip and B.zip with the returned paths. You can also use the extracted cpu.json files. Choose a new report directory.

```sh
python -X utf8 InferFit-Auto.pyz cpu --compare A.zip B.zip --out comparison
```

The client checks model and executable SHA-256, CPU backend, zero GPU layers, batch sizes and sample counts. It recomputes medians from raw rates and writes report.html and samples.csv. A matching executable does not guarantee identical dynamic libraries or identical CPU clocks.

PP512 measures processing of 512 synthetic input tokens. TG128 measures 128 generation steps separately at initial depth zero. Each group uses llama-bench warm-up and three timed trials. Both batch sizes are 512. These tests exclude chat transport and do not measure time to first token. Reported best performance only covers measured thread counts. The target keeps a local ZIP and raw samples under cpu082. Review hostnames and CPU information before sharing.
