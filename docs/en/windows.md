# Local tests on Windows and Linux

[All guides](README.md) · [简体中文](../zh-CN/windows.md)

See the [Studio guide](studio.md) for the standalone EXE. The following commands use the Python runtime and the legacy Tk interface.

## Open the lightweight console

Extract the runtime and double-click InferFit.cmd on Windows, or use the first command below. The console also runs on graphical Linux. It requires Python 3.10+ and Tk. The CLI needs no Tk. Use the top-right selector to switch between English and Simplified Chinese.

```shell
python -X utf8 InferFit-Auto.pyz desktop --lang zh-CN
python -X utf8 InferFit-Auto.pyz desktop --lang en --profile profile.local.json
```

The console starts in local mode unless --profile selects SSH. The target selector shows the local platform and hostname. Remote confirmation shows the SSH destination. Preview does not run benchmarks. Wait for the job to finish, then open the results folder to find local HTML or a remote ZIP. If Tk is unavailable, use the CLI.

## Local mode

Local inference uses only 127.0.0.1. Start your own server supporting /v1/models, streaming /v1/chat/completions and SSE [DONE]. Omit --model when only one model is served. Local.cmd uses the same entry point and defaults to preview.

```shell
python -X utf8 InferFit-Auto.pyz local auto --port 8080 --dry-run
python -X utf8 InferFit-Auto.pyz local scan --run
python -X utf8 InferFit-Auto.pyz local memory --run
python -X utf8 InferFit-Auto.pyz local auto --port 8080 --quick --run --lang zh-CN
python -X utf8 InferFit-Auto.pyz local auto --port 8080 --model my-model --full --run --lang en
```

- scan reads CPU, memory and detected NVIDIA cards without querying a model.
- memory copies a 64 MiB buffer using one thread, about 128 MiB of temporary memory and five trials after warmup. This cannot measure peak multi-channel throughput. See the [Linux memory kernel](memory.md) for full bandwidth testing.
- auto defaults to a fresh quick run without the extra copy test. To resume, pass the same --series and choose a new result directory. --out must not exist. CPU-only endpoints work. Without a unique NVIDIA card, GPU attribution is omitted.
- When INFERFIT_PROFILE is set, local mode checks the hostname and rejects a profile for a different machine. Keep remote profiles separate.

## Platform counters and build

Windows uses [GetSystemTimes](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getsystemtimes) for aggregate CPU activity and [GlobalMemoryStatusEx](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/ns-sysinfoapi-memorystatusex) for physical memory. It does not infer per-core usage, swap usage or EDAC channels. Linux continues to use /proc and sysfs. GPU sampling prefers NVML. Missing readings appear as dashes.

Build from the repository root. The second command runs offline checks against a loopback fixture without calling a real model.

```powershell
.\windows\build.ps1
.\windows\tests\smoke.ps1
```

Keep the generated launchers beside the PYZ. Run.cmd, CPU.cmd, Memory.cmd, Tune.cmd and Experts.cmd still target SSH. The last two restart the service.
