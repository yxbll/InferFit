# Model discovery, providers and local API

[All guides](README.md) · [简体中文](../zh-CN/api.md)

## Local discovery

Choose Models → Scan local. Regardless of the SSH target, this reads catalogs on 127.0.0.1 only, using Ollama 11434, LM Studio 1234, OpenAI-compatible 8080 and one optional extra port. It sends no keys or inference requests. Service names are hints based on common ports. A timeout does not prove there are no models.

Default roots under the user home are .lmstudio/models, .cache/lm-studio/models, .ollama/models, .cache/huggingface/hub and models. OLLAMA_MODELS, HF_HUB_CACHE and HF_HOME are respected. Add folders for other locations. The scan stops after 20,000 entries or ten directory levels. No full-disk search or automatic model loading occurs.

- Served means a model ID was returned. Add a provider to try it or use the local benchmark shortcut to prefill its port and ID. The benchmark needs compatible streaming chat.
- File discovery covers GGUF including standard shards, Safetensors, ONNX and Ollama manifests. It checks metadata and manifests only. It cannot verify weights, licenses, compatibility or live availability.

```shell
python -X utf8 InferFit-Auto.pyz models --files-only --folder ./models --out inventory.json
python -X utf8 InferFit-Auto.pyz models --port 8000 --out services.json
```

## Connect a provider

Choose a preset or custom API in Providers. Enter a lowercase ID starting with a letter, display name, protocol and base URL. Fetch models or enter one ID per line. Save, select a model and send a test prompt. Enable Stream to measure time to first text. Provider usage may incur charges.

| Protocol | Example base | Model list | Chat |
| --- | --- | --- | --- |
| OpenAI Chat Completions | https://api.openai.com/v1 | /models | /chat/completions |
| Anthropic Messages | https://api.anthropic.com/v1 | /models | /messages |
| Gemini | https://generativelanguage.googleapis.com/v1beta | /models | /models/{id}:generateContent |
| Ollama | http://127.0.0.1:11434 | /api/tags | /api/chat |

Keep credentials and queries out of base URLs. Only loopback supports plain HTTP. Other providers require HTTPS. Redirects are rejected. Changing protocols or addresses clears the key. Keys are session-only unless you opt into Windows current-user DPAPI encryption. Provider prompts and replies are not written to the workspace. Keep keys, tokens, logs and real profiles private.

## Local API

Select a port under Local API, default 18765. Start it and copy the session token. The server binds to 127.0.0.1 only. Every request needs Authorization. Browser requests with an Origin header are rejected. Restarting invalidates the previous token. Substitute TOKEN in PowerShell without saving the key in project files.

```powershell
$headers = @{ Authorization = "Bearer TOKEN" }
$base = "http://127.0.0.1:18765"
Invoke-RestMethod "$base/health" -Headers $headers
Invoke-RestMethod "$base/api/v1/metrics" -Headers $headers
Invoke-RestMethod "$base/v1/models" -Headers $headers
```

| GET route | Response |
| --- | --- |
| /health | Version, status and forwarding switch |
| /api/v1/metrics | Last sample for the current target, empty until monitoring starts |
| /api/v1/history | Up to 300 recent samples |
| /api/v1/servers | Server IDs and display names |
| /api/v1/models | Last local scan without file paths |
| /v1/models | Saved models named provider_id/model_id |

Read-only by default. Enable forwarding before starting and confirm. POST /v1/chat/completions calls the selected provider. Only configured models, text messages, a boolean stream flag and max_tokens are accepted. The limits are 64 messages, 8192 total characters and 1–1024 output tokens. An optional system message can come first. The last message must be from the user. JSON and SSE are supported. Tools, images and arbitrary proxy destinations are excluded. One request can run at a time.

```powershell
$body = @{model="demo/my-model"; messages=@(@{role="user";content="Hello"});max_tokens=64;stream=$false} | ConvertTo-Json -Depth 5
Invoke-RestMethod "$base/v1/chat/completions" -Method Post -ContentType "application/json" -Headers $headers -Body $body
```

[OpenAI](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) · [Anthropic](https://platform.claude.com/docs/en/api/messages/create) · [Gemini](https://ai.google.dev/api/generate-content) · [Ollama](https://docs.ollama.com/api/chat) · [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)
