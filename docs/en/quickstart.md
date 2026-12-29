# Quickstart

[All guides](README.md) · [简体中文](../zh-CN/quickstart.md)

For the portable Windows build, run InferFit.exe. See [Studio](studio.md) and [API and model discovery](api.md). The instructions below cover the cross-platform Python kit.

Use Python 3.10 or later. The runtime includes InferFit-Auto.pyz, eight Windows launchers and example profiles. From source, run `python -X utf8 build.py` at the repository root, then enter the versioned directory under dist.

## Choose a target and language

The [desktop console and local tests](windows.md) run on Windows and Linux. Select --lang en or --lang zh-CN, or set INFERFIT_LANG. The default is Simplified Chinese. Language does not change test prompts or JSON field names. Main reports switch languages offline. The legacy GGUF dashboard uses the export language. Low-level errors and raw hardware identifiers retain their original text.

```shell
python -X utf8 InferFit-Auto.pyz desktop --lang en
python -X utf8 InferFit-Auto.pyz local auto --dry-run
```

## Read saved results

Extract a results archive and open report.html. To rebuild it, choose one command for the input format. Select an output directory that does not exist. Extract memory.json before analyzing a memory run.

```shell
python -X utf8 InferFit-Auto.pyz --analyze results.zip --out report-auto
python -X utf8 InferFit-Auto.pyz memory --analyze memory.json --out report-memory
python -X utf8 InferFit-Auto.pyz tune --analyze tuning.zip --out report-threads
python -X utf8 InferFit-Auto.pyz experts --analyze experts.zip --out report-experts
```

## Remote runs

Copy profile.example.json to profile.local.json in the runtime directory. Edit the copy using the [configuration guide](configuration.md). The Python client uses OpenSSH for key mode. The server needs Python 3.10+. Validate the profile locally first. This command does not connect.

```shell
python -X utf8 InferFit-Auto.pyz remote auto --quick --profile profile.local.json --dry-run
```

Check the destination before removing --dry-run. Modes are auto, cpu, memory, tune and experts. On Windows, double-click Run.cmd, CPU.cmd, Memory.cmd, Tune.cmd or Experts.cmd. Results go to the current directory. The last two modes need explicit restart permission. Read their guides before use.

## Direct Linux runs

On the server, create target.local.json with only the target object and its outer target key. Leave SSH settings and private keys on the client. The second command below sends real requests.

```sh
export INFERFIT_PROFILE="$PWD/target.local.json"
python3 InferFit-Auto.pyz --quick
```

Running without arguments prints help. Use --help for usage. Unset INFERFIT_PROFILE before offline analysis if it points to a stale file.
