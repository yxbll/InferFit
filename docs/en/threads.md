# Strata CPU thread sweep

[All guides](README.md) · [简体中文](../zh-CN/threads.md)

Requires a running Strata dsv41 user service under systemd, ss, one NVIDIA GPU, a fixed configuration file and readable startup logs. Read the [profile guide](configuration.md) first. Schedule downtime because every reload interrupts service.

Use Tune.cmd on Windows or set INFERFIT_PROFILE on Linux and run

```sh
python3 InferFit-Auto.pyz tune --run
```

## Compatibility

The existing command must match the following layout. Substitute profile values for the placeholders. The original args and args_written must match, without user_args overrides or an explicit --cpu-threads. The initial expert thread count must equal the physical core count. The log must report effective threads. The API must support /health and the regular local inference endpoints.

```text
<terminal>/.venv/bin/python <terminal>/serve/server.py --engine strata --config <terminal>/<config_name> --port <port>
```

## Ranking

The sweep follows thread_order, then restores and remeasures the original configuration. Each group warms up with 32 tokens, then runs three fixed inputs of about 2K with 128 output tokens at temperature 0. Counts above the physical core count use SMT. Rank by median decode speed after reload. A unique candidate needs a lead over both control medians above 3%, a win against each paired baseline average, and baseline drift of at most 3%. Recommendations are for review only.

## Recovery

The user job stores trial.log, temporary settings and result/InferFit-tuning.zip under v07.* in the work directory. Check progress before restarting a disconnected job. The program uses temporary copies and a runtime unit override and attempts restoration on exit. Verify the log, service state, DropInPaths, and the expected model with loaded set to true at /health. Preserve unrelated overrides.
