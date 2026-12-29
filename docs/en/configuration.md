# Connection profiles

[All guides](README.md) · [简体中文](../zh-CN/configuration.md)

Use config/profile.example.json from source or profile.example.json in the runtime. Save a private copy as profile.local.json. Keep one file per host.

## Client and target

| Field | Meaning |
| --- | --- |
| ssh.host / ssh.user / ssh.port | OpenSSH host or alias, user and SSH port. Client only. |
| ssh.auth | Defaults to key. In password mode, Studio records the verified ssh.fingerprint. Do not add a password field. |
| ssh.identities | Optional local identity paths. Use ~/ or leave empty to let OpenSSH choose. |
| target.hostname | Required exact hostname reported by the remote machine. It can differ from the SSH alias. |
| target.cpu / target.gpu | CPU model substring and full NVIDIA GPU name. Tuning requires both. CPU inference requires only the CPU field. |
| target.work_dir | A single directory name relative to the remote home directory. |
| target.port / target.model | Local API port and full model ID. For a regular benchmark, the ID can be empty if only one model is served. |
| target.reference_mts | Optional comparison rate for memory reports. Firmware readings are retained. |
| target.physical_cores / target.logical_cpus | Available physical and logical processors. Required for tuning and CPU inference, optional for the memory test. |
| target.thread_order | Start with the existing physical core count, then unique alternatives, for example [8, 4, 6, 12]. |
| target.unit | Full systemd user unit name, including .service. |
| target.terminal | Absolute Strata terminal directory, without a trailing slash, spaces or variables. |
| target.config_name | Existing JSON filename in that directory. The log shares its stem and uses .log. |
| target.allow_restart | Defaults to false. Enable only after checking the installation and scheduling downtime. |

Ordinary inference and memory tests need no unit or thread order. Key mode uses strict host key checking and non-interactive public key authentication. Verify the host beforehand. Keep passwords, key contents, tokens and service configuration bodies out of profiles.

The remote job receives the program and the target object in ~/.local/share/inferfit/job.*. The SSH section stays on the client. User jobs also write target.json in their work directory for recovery after a disconnect. Treat job data as private.

## Optional lab schedule

From source, copy config/lab.example.json to lab.local.json. Set INFERFIT_LAB to its path and run `python -m inferfit schedule`. Without a schedule you can still use --host and --card for custom llama-bench runs. SSH jobs do not receive this file.

Create password profiles using [Studio](studio.md). The Windows EXE includes Paramiko. Install it separately for Python. The CLI prompts on an interactive terminal and accepts no password argument.
