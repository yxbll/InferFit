# Contributing · 参与开发

[English development guide](docs/en/development.md) · [中文开发指南](docs/zh-CN/development.md)

- Pair every change in docs/en with its counterpart in docs/zh-CN. Match filenames, command blocks and language links.
- Add offline tests for behavior changes and update public-files.txt when adding distribution files. Rebuild from an extracted source ZIP.
- Use synthetic data. Keep real profiles, credentials, inventories, logs and results private. Document the test method, recovery steps and service downtime before running benchmarks.

- 同步维护 docs/zh-CN 和 docs/en 的同名文件、命令示例和语言切换链接。
- 功能改动附离线测试。新增分发文件时更新 public-files.txt，并从源码包解压重建。
- 使用合成示例。真实连接信息、凭据、机器清单、日志和结果留在本机。实测前写明测试方法、服务中断影响和恢复步骤。
