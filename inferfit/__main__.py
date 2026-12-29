import argparse
import json
import math
import re
import sys
import sqlite3
from pathlib import Path
from . import __version__, auto, runner, schedule, report, results
from .gguf import estimate
from .core import GIB, capacity, hardware, sweep


def positive(value):
    n = int(value)
    if n <= 0:
        raise argparse.ArgumentTypeError("Must be positive")
    return n


def layers(text):
    values = [int(x) for x in text.split(",")]
    if min(values) < 0:
        raise argparse.ArgumentTypeError("Use non-negative layer counts")
    return list(dict.fromkeys(values))


def model_file(text):
    path = Path(text).expanduser()
    if not path.is_file():
        raise argparse.ArgumentTypeError(f"File not found: {path}")
    if re.search(r"-\d{5}-of-\d{5}\.gguf$", path.name, re.I):
        raise argparse.ArgumentTypeError("Use a single-file GGUF; for shards use plan --weights TOTAL_GIB")
    with path.open("rb") as stream:
        if stream.read(4) != b"GGUF":
            raise argparse.ArgumentTypeError("Missing GGUF header")
    return path


def parser():
    app = argparse.ArgumentParser(prog="inferfit", description="InferFit · GGUF / Strata / SSH")
    app.add_argument("--version", action="version", version=__version__)
    sub = app.add_subparsers(dest="command", required=True)
    from .i18n import language_help, text
    language_help(app)
    for command,label in (("monitor",text("只读硬件监控","Read-only telemetry")),("studio",text("Qt 桌面","Qt studio")),("models",text("本地模型","Local model discovery")),("local",text("本机测试","Local tests")),("remote",text("打包版 SSH 远程测试","SSH via PYZ")),("desktop",text("桌面控制台","Desktop console"))):
        sub.add_parser(command,help=label)
    from . import memory, cpu_bench
    cpu_bench.options(sub.add_parser("cpu",help=text("纯 CPU 推理","CPU-only inference")))
    from . import tune
    tune.options(sub.add_parser("experts",help=text("专家与显存调度","Expert placement and memory sweep")),expert=True)
    tune.options(sub.add_parser("tune", help=text("线程寻优","Strata CPU lane sweep")))
    memory.options(sub.add_parser("memory", help=text("多线程内存带宽","DDR topology and bandwidth")))
    auto.options(sub.add_parser("auto", help=text("使用目标配置测试模型服务","Benchmark a running loopback chat service")))
    sub.add_parser("scan", help=text("读取本机设备信息","Show hardware inventory"))
    p = sub.add_parser("plan", help="Estimate capacity in GiB for one GPU")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--weights", type=float, help="Total GGUF size in GiB")
    source.add_argument("--model", type=model_file, help="Local single-file GGUF")
    p.add_argument("--ram", type=float, help="Usable host GiB, default MemAvailable")
    p.add_argument("--vram", type=float, help="Usable GPU GiB, default free memory if exactly one GPU")
    cache = p.add_mutually_exclusive_group(required=True)
    cache.add_argument("--kv", type=float, help="Manual GPU KV cache size in GiB")
    cache.add_argument("--ctx", type=positive, help="Estimate FP16 KV for this context using --model")
    p.add_argument("--reserve", type=float, default=2, help="Extra GPU GiB held back (default 2)")
    b = sub.add_parser("bench", help="Compare single-file GGUFs with llama-bench")
    b.add_argument("models", nargs="+", type=model_file)
    b.add_argument("--layers", type=layers, required=True, help="Comma-separated -ngl values, e.g. 0,8,16")
    b.add_argument("--target", type=float, default=40, help="Decode target in tokens/s")
    b.add_argument("--binary", default="llama-bench")
    b.add_argument("--repeats", type=positive, default=3)
    b.add_argument("--timeout", type=positive, default=900, help="Seconds per configuration")
    b.add_argument("--out", type=Path, help="New JSON report path (will not overwrite)")
    sub.add_parser("schedule", help="List the configured lab batches and expected GPU models")
    single = sub.add_parser("run", help="Run or resume one local benchmark session")
    single.add_argument("models", nargs="+", type=lambda s: Path(s).expanduser())
    single.add_argument("--batch", choices=list(schedule.batches()), metavar="ID",
                        help="See schedule. Requires one model directory")
    single.add_argument("--host", help="Host ID for a custom run")
    single.add_argument("--card", help="Physical card ID for a custom run")
    single.add_argument("--series", default="base", help="Change for a deliberate fresh run")
    single.add_argument("--layers", type=layers, help="Custom GPU layer counts (default 12,99)")
    single.add_argument("--depths", type=layers, help="Prefill depths, e.g. 0,2048,8192")
    single.add_argument("--threads", type=positive)
    single.add_argument("--repeats", type=positive)
    single.add_argument("--device", help="One llama-bench device, e.g. CUDA0")
    single.add_argument("--sensor", help="PCI address for telemetry, e.g. 0000:01:00.0")
    single.add_argument("--binary", default="llama-bench")
    single.add_argument("--timeout", type=positive, default=900)
    single.add_argument("--retry-failed", action="store_true")
    single.add_argument("--dry-run", action="store_true")
    merge = sub.add_parser("merge", help="Merge trusted local SQLite archives")
    merge.add_argument("sources", nargs="+", type=Path)
    merge.add_argument("--db", type=Path, required=True, help="Destination database")
    show = sub.add_parser("report", help="Combine local result databases in one HTML dashboard")
    show.add_argument("--include", type=Path, action="append", default=[])
    for cmd in (single, show):
        cmd.add_argument("--db", type=Path, default=Path("inferfit-results/bench.sqlite"))
        cmd.add_argument("--out", type=Path, default=Path("inferfit-results/report.html"))
        cmd.add_argument("--target", type=float, default=40)
    return app


def main(argv=None):
    from .i18n import invoke
    return invoke(list(sys.argv[1:] if argv is None else argv),dispatch)


def dispatch(argv):
    if argv and argv[0] in ("local","remote","desktop","models","studio","monitor"):
        from .cli import dispatch as client
        return client(argv)
    app = parser()
    args = app.parse_args(argv)
    try:
        if args.command in ("tune","experts"):
            from . import tune
            return tune.execute(args)
        if args.command=="cpu":
            from . import cpu_bench
            return cpu_bench.execute(args)
        if args.command == "memory":
            from . import memory
            return memory.execute(args)
        if args.command == "auto":
            return auto.main(args)
        if args.command == "merge":
            print(f"Imported {results.merge(args.db, args.sources)} attempts")
            return 0
        if args.command == "schedule":
            schedule.show()
            return 0
        if args.command == "scan":
            print(json.dumps(hardware(), indent=2, ensure_ascii=False))
            return 0
        if args.command == "plan":
            details = None
            if args.ctx is not None:
                if args.model is None:
                    app.error("--ctx requires --model. Use --kv for manual planning")
                details = estimate(args.model, args.ctx)
                args.kv = details["kv_gib"]
            if args.ram is None or args.vram is None:
                machine = hardware()
                if args.ram is None:
                    args.ram = machine["available_gib"]
                if args.vram is None and len(machine["gpus"]) == 1:
                    args.vram = machine["gpus"][0]["free_gib"]
            if args.ram is None or args.vram is None:
                app.error("Specify --ram and --vram in GiB for this system")
            weights = args.model.stat().st_size / GIB if args.model else args.weights
            plan = capacity(weights, args.ram, args.vram, args.kv, args.reserve)
            if details:
                plan["metadata"] = details
            print(json.dumps(plan, indent=2))
            return 0

        if not math.isfinite(args.target) or args.target <= 0:
            app.error("Target must be positive and finite")
        if args.command == "run":
            return runner.run(args, model_file)
        if args.command == "report":
            report.export([args.db, *args.include], args.out, args.target)
            print(f"Saved {args.out}")
            return 0
        if args.out and (args.out.exists() or not args.out.parent.is_dir()):
            app.error("Choose a new output file in an existing directory")
        machine = hardware()
        rows = sweep(args.models, args.layers, args.target, args.binary, args.repeats, args.timeout,
                     lambda m, n: print(f"Testing {m}  -ngl {n}", file=sys.stderr, flush=True))
        if args.out:
            with args.out.open("x", encoding="utf8") as f:
                json.dump(dict(version=__version__, hardware=machine, target=args.target,
                               repeats=args.repeats, results=rows), f, indent=2, ensure_ascii=False)
        print(f"  NGL    PP512    TG128   TARGET >= {args.target:g} tok/s    MODEL")
        for row in rows:
            if "error" in row:
                print(f"{row['ngl']:5}   FAILED   {row['model']}  {row['error']}")
            else:
                passed = "YES" if row["meets_target"] else "NO"
                print(f"{row['ngl']:5} {row['pp512']:8.2f} {row['tg128']:8.2f}   {passed:20} {row['model']}")
        return int(all("error" in row for row in rows))
    except KeyboardInterrupt:
        print("Interrupted. Completed run jobs remain in SQLite.", file=sys.stderr)
        return 130
    except (OSError, ValueError, argparse.ArgumentTypeError, sqlite3.Error) as exc:
        app.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
