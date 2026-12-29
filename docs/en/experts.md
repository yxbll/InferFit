# Strata expert placement and VRAM

[All guides](README.md) · [简体中文](../zh-CN/experts.md)

This experiment targets a specific DeepSeek dsv41 layout. It requires the [thread sweep](threads.md) prerequisites, 18 physical cores, at least 24 logical CPUs, 5 experts per token, 40 main layers with 384 experts per layer and a maximum context of 262144. Each fixed prompt must yield 2057 input tokens. A different model, template or log format can stop the run. Use a dedicated maintenance window.

On Windows run Experts.cmd. On Linux set INFERFIT_PROFILE and run

```sh
python3 InferFit-Auto.pyz experts --run
```

Allow 40 minutes and six user service restarts for a normal sweep. The v08.* directory contains trial.log, profile counts and result/InferFit-experts.zip. After disconnecting, check job progress and service recovery first.

## Candidates and controls

Measure the existing service and calibrate with independent synthetic inputs. Candidates load the same read-only expert profile. The main weights, Engram, quantization, vision settings, experts per token and DSpark settings stay fixed.

| Candidate | Threads | Prefill chunk | Reserve MiB | Recent slots | Settle budget ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hot profile | 18 | Default 4096 | Default 600 | Default 8 | Default 800 |
| Resident | 22 | 2304 | 512 | 0 | 200 |
| Swift | 20 | 2304 | 512 | 0 | 0 |
| Balanced | 24 | 2304 | 512 | 2 | 80 |

Swift also sets the transfer ring to 384 MiB. Each group warms up with 32 tokens, then runs three sequential fixed prompts with 512 output tokens at temperature 0. The restored service supplies the second control. Three new seeds run on the warm service outside the ranking.

All three decode rates must exceed 16 tokens/s and both answer checks must pass. A recommendation additionally needs lower median first text latency than both controls, at least two paired wins each on speed and latency over the restored control, and over 3% higher median end-to-end speed than both controls. No changes are applied automatically. Two checks cannot establish overall quality. Multiple factors change together. Calibration frequencies do not measure VRAM hits. Keep profiles specific to their model.
