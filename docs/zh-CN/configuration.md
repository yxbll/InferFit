# 配置指南

[文档目录](README.md) · [English](../en/configuration.md)

仓库模板为 config/profile.example.json，运行包内为 profile.example.json。不要直接改动会被分发的示例文件。将副本保存到 private 目录或使用 profile.local.json。推荐每台机器单独维护一份。

## 两个独立的配置段

| 字段 | 含义 |
| --- | --- |
| ssh.host / ssh.user / ssh.port | OpenSSH 主机名、用户、SSH 端口。只在客户端使用 |
| ssh.auth | key 为原有公钥模式。选择 password 时由 Studio 登录并记录已核对的 ssh.fingerprint。不要填写密码字段。 |
| ssh.identities | 可选的本机身份文件路径列表，支持 ~/。留空时由 OpenSSH 选择身份 |
| target.hostname | 目标机 hostname 的精确值，必须填写。可与 SSH 别名不同 |
| target.cpu / target.gpu | CPU 型号包含的文本与 NVIDIA 完整名称。调优须填两者，纯 CPU 推理只要求填写 CPU |
| target.work_dir | 在远端用户主目录下创建的单层目录名 |
| target.port / target.model | 推理 API 的本地端口与完整模型 ID。常规测试若端点仅有一个模型，可将 model 留空 |
| target.reference_mts | 可选内存对照速率，不覆盖固件记录 |
| target.physical_cores / target.logical_cpus | 进程可用的物理核与逻辑 CPU 数。调优与纯 CPU 推理必填，内存测试可留空自动检测 |
| target.thread_order | 线程扫描顺序。首项必须为原服务实际使用的物理核数，其余为互不重复的候选，例如 [8, 4, 6, 12] |
| target.unit | 已有的 systemd 用户服务全名，含 .service 后缀 |
| target.terminal | Strata terminal 的绝对路径，不带末尾斜杠，不支持空格或变量 |
| target.config_name | terminal 下已有 JSON 配置文件名。日志与之同名，扩展名为 .log |
| target.allow_restart | 默认 false。只有明确接受服务中断并核对部署布局后才设为 true |

只做常规测试和内存测试时，不需要填写服务单元或线程扫描计划。公钥模式使用严格主机密钥校验和非交互式公钥登录。需要预先建立可信主机记录。请勿把密码、私钥内容、授权令牌或服务配置正文放进档案。

远端任务在 ~/.local/share/inferfit/job.* 接收程序与 target 副本。程序只转发 target，不转发 ssh 段。用户级任务会在工作目录另存 target.json，供断线后完成实验与恢复。上传记录可能包含机器信息，应按私有数据管理。

## 可选的实验室排期

源码模式可按 config/lab.example.json 建立独立的 lab.local.json，通过 INFERFIT_LAB 指定路径。运行 python -m inferfit schedule 查看。没有排期时仍可按 --host 和 --card 自定义 llama-bench 任务。排期不随 SSH 请求发送。

密码方式请从 [Studio 账号密码登录](studio.md) 创建。Windows EXE 已内置依赖。通过 Python 运行时安装 Paramiko。命令行模式只在交互终端中提示输入密码，不接受密码参数。
