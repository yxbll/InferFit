# 自定义模型、扫描与本地 API

[文档目录](README.md) · [English](../en/api.md)

## 本地发现

点击“模型库 → 扫描本机”。此操作与顶部选择的 SSH 目标无关，只向 127.0.0.1 上的 Ollama 11434、LM Studio 1234、OpenAI 兼容端口 8080 及指定的一个附加端口请求模型列表。不发送密钥或推理请求。服务名称由常用端口推测，端口未响应不等于模型不存在。

程序检查用户目录的 .lmstudio/models、.cache/lm-studio/models、.ollama/models、.cache/huggingface/hub 和 models，并尊重 OLLAMA_MODELS、HF_HUB_CACHE 与 HF_HOME。通过“添加目录”查找其他位置。最多检查 20,000 个目录项和 10 层目录，不遍历整块磁盘或自动加载权重。

- 服务列出表示端点返回了模型 ID。可用“添加到提供商”继续测试或“用于本机测试”预填端口和 ID，后者仍要求兼容流式聊天端点。
- 磁盘记录识别 GGUF 及标准分片、Safetensors、ONNX 和 Ollama 清单。仅检查文件元数据和清单，不校验模型内容、许可证或硬件兼容性。模型文件不能直接作为在线模型调用。

```shell
python -X utf8 InferFit-Auto.pyz models --files-only --folder ./models --out inventory.json
python -X utf8 InferFit-Auto.pyz models --port 8000 --out services.json
```

## 连接提供商

在“模型提供商”选择服务预设或自定义 API。填写小写字母开头的 ID、显示名称、协议和根地址。点击“获取可用模型”或每行填写一个模型 ID。保存后选择模型，输入问题并点击“发送测试”。开启流式时显示首段等待。外部调用可能计费。

| 协议 | 根地址示例 | 模型列表 | 对话 |
| --- | --- | --- | --- |
| OpenAI Chat Completions | https://api.openai.com/v1 | /models | /chat/completions |
| Anthropic Messages | https://api.anthropic.com/v1 | /models | /messages |
| Gemini | https://generativelanguage.googleapis.com/v1beta | /models | /models/{id}:generateContent |
| Ollama | http://127.0.0.1:11434 | /api/tags | /api/chat |

服务商根地址不能带密钥、查询参数或账号信息。只有回环地址允许 HTTP，其他服务要求 HTTPS。不会跟随重定向。切换协议或地址后重输密钥。默认仅在内存保存密钥，Windows 可选择当前用户 DPAPI 加密。提供商请求与回复不会写入工作区。API 密钥、会话令牌、含设备信息的日志和实际档案不应上传。

## 本地接口

在“本地 API”选择端口，默认 18765，点击启动并复制当前会话令牌。仅绑定 127.0.0.1，所有请求必须包含 Authorization 请求头，不接受带 Origin 的浏览器请求。重启服务后旧令牌失效。下面示例替换 TOKEN 后在 PowerShell 运行，不要把真实令牌写入项目文件。

```powershell
$headers = @{ Authorization = "Bearer TOKEN" }
$base = "http://127.0.0.1:18765"
Invoke-RestMethod "$base/health" -Headers $headers
Invoke-RestMethod "$base/api/v1/metrics" -Headers $headers
Invoke-RestMethod "$base/v1/models" -Headers $headers
```

| GET 路径 | 返回内容 |
| --- | --- |
| /health | 版本、服务状态、转发开关 |
| /api/v1/metrics | 当前目标的最后一个采样点，未监控时为空 |
| /api/v1/history | 最近最多 300 个采样点 |
| /api/v1/servers | 服务器 ID 与显示名称 |
| /api/v1/models | 最近一次本地扫描结果，省略文件路径 |
| /v1/models | 已保存模型，ID 为 provider_id/model_id |

默认只读。需先勾选允许对话转发，再启动服务并确认。POST /v1/chat/completions 会向对应提供商发起实际调用。只接受已配置的模型、纯文本 messages、stream 布尔值和 max_tokens。限制为 64 条消息、合计 8192 字符、1 至 1024 个输出 token。可选一条开头的 system 消息，最后一条必须是 user。支持 JSON 和 SSE，不支持工具调用、图像或任意代理地址。一次只转发一个请求。

```powershell
$body = @{model="demo/my-model"; messages=@(@{role="user";content="Hello"});max_tokens=64;stream=$false} | ConvertTo-Json -Depth 5
Invoke-RestMethod "$base/v1/chat/completions" -Method Post -ContentType "application/json" -Headers $headers -Body $body
```

[OpenAI](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) · [Anthropic](https://platform.claude.com/docs/en/api/messages/create) · [Gemini](https://ai.google.dev/api/generate-content) · [Ollama](https://docs.ollama.com/api/chat) · [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)
