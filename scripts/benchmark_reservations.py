"""Mede três disputas reais em assentos livres distintos; ocupa três assentos."""
import argparse
import json
from pathlib import Path
from urllib.request import urlopen

from scripts.benchmark import environment
from scripts.concurrency import race


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:5000")
    parser.add_argument("--output", type=Path, default=Path("artifacts/local/concorrencia.json"))
    parser.add_argument("--attempts", type=int, choices=range(2, 49), default=20)
    parser.add_argument("--repeats", type=int, choices=range(1, 11), default=3)
    args = parser.parse_args()
    with urlopen(args.url.rstrip("/") + "/api/state", timeout=15) as response:
        state = json.load(response)
    free = [s["id"] for s in state["seats"] if not s["reserved"]]
    if len(free) < args.repeats:
        raise SystemExit("Assentos livres insuficientes para as repetições")
    results = [race(args.url, seat, args.attempts) for seat in free[:args.repeats]]
    report = dict(environment=environment(), url=args.url, results=results)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if any((r["accepted"], r["conflicts"], r["errors"]) != (1, args.attempts - 1, 0) for r in results):
        raise SystemExit("Disputa inesperada; consulte o relatório")
