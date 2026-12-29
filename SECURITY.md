# Security and privacy · 安全与隐私

## Report privately

Please use [GitHub private vulnerability reporting](https://github.com/yxbll/InferFit/security/advisories/new) for security issues. Include the release tag, operating system, affected feature, expected behavior and a minimal reproduction with placeholders. Never attach a real connection profile, password, token, model, private log or unredacted result archive.

If the private form is unavailable, open an issue asking for a confidential reporting channel. Leave out sensitive details. Ordinary bugs and feature requests can use the issue templates.

## Before running a test

- **SSH.** Check the destination shown in the confirmation dialog. Verify the server fingerprint through a trusted channel. Do not accept an unexpected change. Use an account restricted to the intended workload.
- **Providers.** Check the base URL and model name before sending any prompt. A provider may retain requests or charge for them. Use session-only keys on shared devices. Optional Windows encryption is associated with the current user.
- **Local API.** Keep it disabled unless needed. Treat its bearer token as private. Forwarding allows clients with that token to spend provider quota. Stop the server to invalidate the token.
- **Reports.** A report or screenshot can reveal hostnames, directories, model IDs, timestamps and device information. Use sample data for public issues. Open only trusted HTML files, archives and SQLite databases.
- **Maintenance.** Strata sweeps interrupt service. Keep a working configuration backup, reserve downtime and check recovery before returning traffic.
- **Downloads.** Compare the archive to the release checksums. Checksums help detect corruption. The Windows beta does not have an Authenticode signature.

## 私下报告问题

涉及安全或隐私时，请使用 [GitHub 私密报告](https://github.com/yxbll/InferFit/security/advisories/new)。说明版本、系统、受影响功能、预期行为及使用占位符的最小复现步骤。不要附上真实连接档案、密码、令牌、模型、私人日志或未经脱敏的结果包。

如果私密表单不可用，可在普通 Issue 中仅请求建立私密渠道，先不要披露具体细节。

## 运行前检查

- 核对 SSH 目标和主机指纹。指纹变化时先通过可信渠道确认主机身份。使用仅具备所需权限的账号。
- 发送提示词前核对提供商地址与模型名。外部服务可能保留请求并计费。共享电脑建议只在本次会话使用密钥。
- 本地 API 按需开启。持有令牌的客户端可在开启转发后消耗模型额度。停止服务后，令牌立即失效。
- 报告和截图可能带有主机名、路径、模型标识、时间及硬件信息。公开反馈使用模拟数据，只打开可信文件。
- Strata 参数扫描会中断服务。先备份、安排维护窗口，完成后确认恢复状态。
- 下载后核对校验值以发现文件损坏。Windows Beta 暂未进行 Authenticode 签名。
