"""Benchmark de CPU com retrato da API ou arquivo de entrada explícito."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
from urllib.request import urlopen

from cinema.simulation import benchmark


def environment():
    return dict(python=platform.python_version(), os=platform.platform(),
                cpu=platform.processor(), logical_cpus=os.cpu_count(),
                available_cpus=os.process_cpu_count(), timestamp=datetime.now(timezone.utc).isoformat())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--url", help="Ex.: http://localhost:5000")
    source.add_argument("--snapshot", type=Path)
    parser.add_argument("--count", type=int, default=20000)
    parser.add_argument("--groups", type=int, default=80)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--processes", type=int, default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.url:
        with urlopen(args.url.rstrip("/") + "/api/state", timeout=15) as response:
            state = json.load(response)
        available = [s["id"] for s in state["seats"] if not s["reserved"]]
    else:
        available = json.loads(args.snapshot.read_text(encoding="utf-8"))["available_seats"]
    result = dict(environment=environment(),
                  source=args.url or str(args.snapshot),
                  measurement="perf_counter; inclui criação, IPC e encerramento do pool; ordem alternada",
                  result=benchmark(available, args.count, args.groups, args.repeats,
                                   args.processes, args.seed))
    output = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    print(output)
