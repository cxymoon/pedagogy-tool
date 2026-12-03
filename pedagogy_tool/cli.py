import argparse
import functools
import http.server
import json
from pathlib import Path
import sys
from .records import read, write, normalize, export, summarize, validate

ROOT = Path(__file__).resolve().parents[1]


def resolve_generate_options(args):
    """Resolve a small JSON config, then apply explicit CLI overrides."""
    config = json.loads(Path(args.config).read_text()) if args.config else {}
    if not isinstance(config, dict):
        raise ValueError("Generation config must be a JSON object")
    defaults = {"rollouts": 20, "depth": 10, "seed": 42, "scene": "error_correction"}
    unknown = set(config) - set(defaults)
    if unknown:
        raise ValueError("Unknown generation config keys: " + ", ".join(sorted(unknown)))
    for key, default in defaults.items():
        value = getattr(args, key)
        if value is None:
            value = config.get(key, default)
        if type(value) is not type(default):
            raise ValueError("Invalid type for config option " + key)
        setattr(args, key, value)
    if args.scene not in ("error_correction", "debate", "analogical"):
        raise ValueError("Unsupported MASTER scene: " + args.scene)
    return args


def main(argv=None):
    parser = argparse.ArgumentParser(description="Pedagogy · teaching data augmentation")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("replay", help="Copy archived demo records, offline")
    p.add_argument("--method", choices=["all", "master", "edumcts"], default="all")
    p.add_argument("--input", default=str(ROOT / "examples/curated.json"))
    p.add_argument("--output", required=True)
    p = sub.add_parser("convert", aliases=["export"], help="Import or export trajectories and SFT data")
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--format", choices=["native", "alpaca", "sharegpt", "markdown"], default="native")
    p.add_argument("--student-only", action="store_true", help="Remove teacher text (does NOT implement context-only loss masking)")
    p = sub.add_parser("summarize", help="Aggregate only the supplied records")
    p.add_argument("--input", required=True)
    p.add_argument("--output")
    p = sub.add_parser("validate", help="Check record schema and tree integrity")
    p.add_argument("--input", required=True)
    p = sub.add_parser("generate", help="Generate with a real API; explicit opt-in required")
    p.add_argument("--method", choices=["master", "edumcts"], required=True)
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--model")
    p.add_argument("--config", help="JSON options; explicit CLI flags take precedence")
    p.add_argument("--scene", choices=["error_correction", "debate", "analogical"], default=None)
    p.add_argument("--analogy")
    p.add_argument("--rollouts", type=int)
    p.add_argument("--depth", type=int)
    p.add_argument("--seed", type=int)
    p.add_argument("--allow-api", action="store_true", help="Acknowledge that generation makes billable API calls")
    p = sub.add_parser("smoke", help="Exercise real MCTS code with a labeled synthetic client; no API")
    p.add_argument("--output", required=True)
    p = sub.add_parser("serve", help="Serve the static showcase locally")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--directory", default=str(ROOT / "dist"))
    args = parser.parse_args(argv)
    try:
        if args.cmd == "serve":
            from .web_server import serve
            serve(args.directory,args.host,args.port)
            return
        if args.cmd == "smoke":
            from .generate import generate_edu, SmokeLLM
            r = generate_edu({"problem": "Solve x + 2 = 5.", "reference": "3"}, SmokeLLM(), rollouts=8, depth=4)
            r["provenance"]["origin"] = "SYNTHETIC SMOKE TEST; not research evidence"
            write(args.output, [r])
            print("Offline MCTS smoke fixture saved.")
            return
        if args.cmd == "generate":
            resolve_generate_options(args)
            if not args.allow_api:
                parser.error("API generation requires --allow-api. Use replay or smoke for offline operation.")
            if args.rollouts < 1 or args.depth < 2:
                parser.error("--rollouts must be positive and --depth must be at least 2")
            from .generate import client_from_env, generate_edu, generate_master
            client = client_from_env(args.model)
            samples = read(args.input)
            analogy = read(args.analogy)[0] if args.analogy else None
            output = []
            for i, sample in enumerate(samples):
                r = generate_edu(sample, client, args.rollouts, args.depth, args.seed+i) if args.method == "edumcts" else generate_master(sample, client, args.scene, analogy)
                validate(r)
                output.append(r)
                write(args.output, output)  # Checkpoint completed problems, never credentials.
                print(f"Saved {i+1}/{len(samples)}", flush=True)
            return
        records = [normalize(r) for r in read(args.input)]
        if args.cmd == "replay":
            records = [r for r in records if args.method == "all" or r["method"] == args.method]
            write(args.output, records)
            print(f"Replayed {len(records)} archived records; no model calls.")
        elif args.cmd in ("convert", "export"):
            values = [export(r, args.format, args.student_only) for r in records]
            if args.format == "markdown":
                p = Path(args.output);p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("\n\n---\n\n".join(values))
            else:
                write(args.output, values)
            print(f"Exported {len(records)} records as {args.format}.")
        elif args.cmd == "validate":
            print(f"Validated {len(records)} records and {sum(len(r.get('tree', [])) for r in records)} tree nodes.")
        elif args.cmd == "summarize":
            report = summarize(records)
            if args.output:
                write(args.output, report)
            print(json.dumps(report, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"pedagogy: {exc}", file=sys.stderr)
        raise SystemExit(2)
    except KeyboardInterrupt:
        print("Stopped.")
