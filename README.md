# InferFit Studio

**[简体中文](README.zh-CN.md) · English**　|　[Windows x64 download](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2-windows-x64.zip) · [v0.10.2 Beta](https://github.com/yxbll/InferFit/releases/tag/v0.10.2-beta) · [Documentation](docs/en/README.md)

**Find out where your local LLM spends its time.** Measure the wait for first text, decode speed and total request time. View CPU, GPU, memory and PCIe activity alongside the run, on your own computer or a Linux host over SSH.

![InferFit Studio showing CPU, GPU, RAM, VRAM, temperature, power and PCIe charts from a recorded run with identifiers removed](docs/images/monitor-en.png)

*This paused view shows 120 samples from a real inference run. Time is relative to the first recorded point. Host, hardware and model identifiers are hidden. Your results will depend on the workload.*

## Try it in three steps

1. **Open Studio.** Extract the [portable Windows ZIP](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2-windows-x64.zip) and run `InferFit.exe`. Python and Qt are bundled. The unsigned beta starts idle. Switch language in the upper right.
2. **Pick a target.** Choose **Local** or add a Linux host under **Servers**. **Start monitor** reads sensors without submitting a prompt. You can also open an existing recording under **History**.
3. **Run a comparison.** With a compatible model server already running, open **Benchmarks → Custom inference**. Try `2K, 4K, 8K` with 512 output tokens and three runs per size. **Preview** checks the plan offline. **Start test** sends nine timed requests plus any warmup and calibration calls.

[Desktop guide](docs/en/studio.md) · [SSH profiles](docs/en/configuration.md) · [Benchmark methods](docs/en/benchmark.md) · [Reading the reports](docs/en/quickstart.md)

## Compare like with like

![Custom inference preview with three prompt sizes, a 512-token output cap and nine timed requests](docs/images/custom-en.png)

If a longer prompt feels slower, compare the first-text column with decode tokens/s. The wait includes queueing and input processing. Decode speed comes from the server when available. End-to-end speed includes the wait. Keep the model, quantization, output length and concurrency fixed when comparing machines.

Use **My prompt** to repeat your own text. A normal early stop counts at its actual length. The benchmark report omits prompt and response text. A model provider may have its own logging policy.

## Read a trace

[![Historical sensor curves with CPU, GPU, memory, power and PCIe data, shown on an elapsed time axis](docs/images/history-en.png)](docs/images/history-en.png)

The full recording contains 407 samples. The CPU trace rises six times while GPU activity stays high. One impossible PCIe reading is excluded. The chart shows where to look more closely, but does not establish the cause of a slowdown. Horizontal spacing follows sample order.

## Find models and connect providers

Open **Models → Scan local** to list models advertised on loopback and weights found on disk. A file alone does not mean an endpoint is serving the model.

<details>
<summary>View the custom provider form</summary>

![Custom model provider form with blank credentials and model list](docs/images/provider-en.png)

</details>

Studio supports OpenAI Chat Completions, Anthropic Messages, Gemini and Ollama. The optional [local API](docs/en/api.md) binds to loopback, requires a session token and starts read-only. Request forwarding requires separate opt-in and may incur provider fees.

## What runs where

| Task | Requirements |
| --- | --- |
| [Desktop and local tests](docs/en/windows.md) | Windows x64 portable app or Python 3.10+ on Windows and Linux. The Qt GUI needs a display. |
| [Inference](docs/en/benchmark.md) | A local server exposing `/v1/models`, streaming `/v1/chat/completions` and token counts. GPU metrics depend on the driver. |
| [GPU and CPU telemetry](docs/en/studio.md) | Windows or Linux. NVIDIA readings use NVML or nvidia-smi. A dash marks an unavailable counter. |
| [GGUF planning](docs/en/gguf.md) and [CPU comparison](docs/en/cpu.md) | Plan from a size estimate or GGUF metadata. Measured GGUF runs require your own compatible llama-bench and weights. |
| [Full memory tests](docs/en/memory.md) | Linux x86-64, AVX2, FMA, GCC and OpenMP. Local memory copy is also available on Windows. |
| [Thread sweeps](docs/en/threads.md) and [expert placement](docs/en/experts.md) | Experimental, layout-specific Strata dsv41 support. These jobs restart the model service several times. Reserve a maintenance window. |

No model weights, API credentials, live server profiles or inference engines are included.

## Build or use the CLI

Download the [Python runtime](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2.zip) or build from the repository root. The following commands run no benchmark and require no server.

```sh
python -X utf8 build.py
python -X utf8 dist/InferFit-v0.10.2/InferFit-Auto.pyz --lang en --help
python -X utf8 dist/InferFit-v0.10.2/InferFit-Auto.pyz local auto --dry-run --lang en
```

**Beta downloads:** [Windows app](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2-windows-x64.zip) · [Python kit](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2.zip) · [Source kit](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/InferFit-v0.10.2-source.zip) · [SHA-256 checksums](https://github.com/yxbll/InferFit/releases/download/v0.10.2-beta/SHA256SUMS.txt)

Keep profiles, keys, logs and hardware reports private. Before sharing a screenshot, check the hostname, model ID and paths. See [security guidance](SECURITY.md) for reporting sensitive issues.

[Development](docs/en/development.md) · [Windows build](windows/README.md) · [Contributing](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [Apache-2.0](LICENSE) · [Third-party notices](THIRD_PARTY.md)
