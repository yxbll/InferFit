# GGUF capacity planning and local benchmarks

[All guides](README.md) · [简体中文](../zh-CN/gguf.md)

Run from the repository root. The first command calculates a budget. The second reads a local, single-file GGUF.

```sh
python3 -m inferfit plan --weights 20 --ram 120 --vram 16 --kv 2 --reserve 2
python3 -m inferfit plan --model ./model.gguf --ctx 8192 --ram 120 --vram 16
```

With 16 GiB free, KV and reserve leave room for 12 GiB of weights. A 20 GiB model needs at least 8 GiB of additional host memory. --ctx assumes one sequence, FP16 KV and full attention. Use --weights and --kv for shards or unsupported layouts. Capacity estimates cannot predict throughput.

## Run and resume

Supply compatible llama-bench and model files on Linux. Preview paths and jobs before measuring. With multiple adapters, match --device to --sensor. Card labels alone do not select hardware.

```sh
python3 -m inferfit run ./model.gguf --host lab --card A --layers 0,12,99 --dry-run
python3 -m inferfit run ./model.gguf --host lab --card A --layers 0,12,99 --depths 0,2048 --repeats 5
python3 -m inferfit report --target 40
```

The default inferfit-results directory contains bench.sqlite and report.html. Repeat the command to resume, use --retry-failed for failures, and change --series for a different configuration. Depth zero tests PP512 and TG128. Other depths measure TG128 after prefill. Check actual layer placement in the logs.

## Compare hardware

Use [INFERFIT_LAB](configuration.md) to configure batches. Keep the model, software and host constant across cards. Use the same physical card across hosts. Repeat the control before and after the experiment. Stop writers and use trusted databases only.

```sh
python3 -m inferfit merge first.sqlite second.sqlite --db combined.sqlite
python3 -m inferfit report --db combined.sqlite --out combined.html
```

SQLite files may contain paths, commands and hardware details. Review both raw data and reports before sharing.
