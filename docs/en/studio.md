# InferFit Studio

[All guides](README.md) · [简体中文](../zh-CN/studio.md)

## Portable Windows application

Extract the Windows ZIP on Windows 10 / 11 x64 and double-click InferFit.exe. The EXE can also run alone. It bundles Python and Qt, and needs no Linux subsystem. Startup unpacks runtime libraries in a temporary directory. Password login is built in. Key mode still uses an OpenSSH client on PATH. Supply your own models and drivers.

Startup does not connect to hosts, scan disks, open HTTP listeners or run benchmarks. Choose English or Simplified Chinese at the top right. The sidebar contains monitoring, benchmarks, servers, models, providers and local API settings. Personal settings live under %LOCALAPPDATA%\InferFit on Windows or ~/.local/share/inferfit on Linux.

```powershell
.\InferFit.exe --lang zh-CN
.\InferFit.exe --sign-in
.\InferFit.exe --sign-in --profile .\profile.local.json
.\InferFit.exe --profile .\profile.local.json
.\InferFit.exe --data-dir .\my-workspace
```

One window can use each data directory. --profile links an SSH profile and preselects its target without copying identity files. --data-dir selects an independent workspace. Re-enter any encrypted Windows keys after migrating to another computer or account.

## Manage multiple servers

1. Under Servers → Add server → Password, enter the IP or DNS name, Linux username and password. Select Sign in & save. Port 22 is the default. The server reports hostname, CPU and core counts. Use SSH key mode or [import a profile](configuration.md) for public keys. Validate stays offline. Test SSH checks the connection.
2. Select a server in the table or use the target selector. Switching stops and clears old samples without starting a new job.
3. Editing a linked profile creates a managed copy. Changed connections do not inherit restart permission. Removing an entry leaves its profile on disk.
4. In Benchmarks, preview before starting. Thread and expert sweeps restart Strata and need downtime. Workspace results and logs are saved in results and logs.

## Password sign-in

Enter the password only in the app. For a new server, compare its fingerprint with a trusted console before confirming. Changed keys stop the connection. The server must already accept SSH password authentication. No server settings are changed. Key-only or multi-factor servers require a suitable alternative. Live tests still require Linux and Python 3.10+.

Passwords last for this session by default. Remember password uses current-user Windows DPAPI, bound to the profile, host, port, account and fingerprint. To discard a saved password, clear the checkbox and sign in again. No password goes into profile JSON, command arguments or test results. --sign-in opens the form directly and --profile prefills an account without signing in.

## Monitoring and history

Choose a 1, 2 or 5 second interval and start the monitor. Charts display up to 120 recent points. Sensors and CSV export use up to 300. Hover to inspect values in sample order. The interval excludes sensor query overhead. Pausing retains the trace. The default GPU is the first detected NVIDIA card. If NVML is unavailable, the sampler tries nvidia-smi. Dashes indicate missing values. The Windows EXE includes psutil for logical CPU readings.

History accepts an InferFit result ZIP with sensor samples, results.json, monitor JSONL or exported CSV. View all points or slide a 120, 60 or 30 point window. The limit is 32 MiB and 30,000 points. PCIe values above the theoretical link ceiling appear as gaps. The file stays unchanged. History does not replace live API data.

The following CLI commands read actual sensors. The second transfers a temporary observer over SSH. Neither sends inference requests.

```shell
python -X utf8 InferFit-Auto.pyz monitor --local --interval 2 --samples 30 --out local.jsonl
python -X utf8 InferFit-Auto.pyz monitor --profile profile.local.json --interval 1 --samples 60 --out remote.jsonl
```

## Linux and source installations

Install the optional GUI dependencies for Python 3.10+ and use a graphical session. Run the packaged PYZ to dispatch SSH jobs.

```sh
python -m pip install ".[studio]"
python -X utf8 build.py
python -X utf8 dist/InferFit-v0.10.2/InferFit-Auto.pyz studio --lang en
```

The older desktop command still launches the smaller Tk interface without the new monitor and API pages. Offline analysis and SSH CLI use do not require Qt.
