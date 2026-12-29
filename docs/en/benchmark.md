# Inference benchmark

[All guides](README.md) · [简体中文](../zh-CN/benchmark.md)

Use local auto --run on Windows or Linux for the quick plan. Run.cmd runs the full plan over SSH. For direct Linux runs, set INFERFIT_PROFILE and choose one command from the runtime directory.

```sh
python3 -u InferFit-Auto.pyz --quick
python3 -u InferFit-Auto.pyz --series baseline
python3 -u InferFit-Auto.pyz --series other-offload
```

The target needs /v1/models and /v1/chat/completions on 127.0.0.1 with SSE and [DONE]. Override the configured port and model with --port and --model. A regular run leaves the service running. Change --series when changing weights, devices or settings under the same name to avoid resuming older work.

Quick mode runs 2K and 4K inputs three times each with 128 output tokens. The full plan adds three short prompts with 128 output tokens and tests five input lengths from 2K to 32K five times each with 512 output tokens. Requests are sequential at temperature 0. Warmup, calibration, incomplete counts and long inputs outside ±5% are excluded.

## Custom inference

In Studio choose Benchmarks → Task → Custom inference. Set the port, model ID, output limit (1–32768), trials per size (1–20), temperature (0–2) and warmup. InferFit.exe --custom opens this page directly. Preview the target and run count before starting. The test sends requests without restarting the service.

- By input size: enter 1–8 unique comma-separated sizes, e.g. 512, 2K, 8K. 1K is 1024 tokens. Each size can range from 128 to 262144. Reserve room for the output. Generated prompts are calibrated separately. Input counts must be within 5% of target and generation must reach the cap.
- My prompt: send the original text without length calibration. Normal early stops count. Measured input and output lengths are shown. The backend may cache or log requests, so avoid sensitive content.
- Each run starts fresh. Requests are sequential. Warmup and calibration are excluded. Reports omit prompt and reply text. Verbatim prompt comparisons are disabled because identical input cannot be verified.

For CLI use, create plan.local.json with the following three-size plan. Replace inputs with a prompt string for a verbatim request. Optional port and model values override the current profile for this run only.

```json
{"inputs":"2K, 4K, 8K","output":512,"repeats":3,"temperature":0,"warmup":true}
```

```shell
python -X utf8 InferFit-Auto.pyz local auto --custom plan.local.json --dry-run
python -X utf8 InferFit-Auto.pyz local auto --custom plan.local.json --run
python -X utf8 InferFit-Auto.pyz remote auto --profile profile.local.json --custom plan.local.json --dry-run
```

## Results

Keep report.html and results.json together. Save the remote backup at auto-v05/InferFit-results.zip under the work directory before the next run. Review the model ID, hardware, motherboard, driver, port and timestamps before sharing.

```shell
python -X utf8 InferFit-Auto.pyz --analyze new.zip --baseline old.zip --out comparison
```

Compare identical plans and model ID suffixes. Matching aliases cannot establish identical weights. First text includes reasoning, queueing and preprocessing. End-to-end speed runs through the last text segment. The backend reports decode speed.

## Signals

The sampler uses NVML for one NVIDIA GPU with an nvidia-smi fallback, and reads CPU time from /proc/stat on Linux or GetSystemTimes on Windows. Other processes can affect both. Samples crossing the first text boundary are excluded. Metrics require three readings per run. The report aggregates per-run medians or event shares across runs. A signal needs a majority of at least three runs. Missing values stay unknown.

Thresholds are 85% CPU, 95% busiest logical CPU, 90% GPU activity, 85% memory activity, 25% power limiting, 1% thermal or power brake events and 75% of theoretical one-way PCIe bandwidth. Impossible link readings remain in the raw data only. Use --no-copy to omit the separate copy test.
