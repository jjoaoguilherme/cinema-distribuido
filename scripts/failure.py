"""Para o consumidor pelo terminal, cria duas reservas e registra a recuperação.

Exige Docker Compose e sistema iniciado. Ocupa dois assentos livres de verdade.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time
from urllib.request import Request, urlopen


def compose(*args):
    return subprocess.run(["docker", "compose", *args], check=True,
                          capture_output=True, text=True, encoding="utf-8", timeout=90).stdout


def http(url, path, data=None):
    request = Request(url.rstrip("/") + path,
        data=None if data is None else json.dumps(data).encode(),
        headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=15) as response:
        return json.load(response)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:5000")
    parser.add_argument("--output", type=Path, default=Path("artifacts/local/falha"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    since = datetime.now(timezone.utc).isoformat()
    report = dict(started=since, url=args.url, status="failed")
    stopped = False
    try:
        initial = http(args.url, "/api/state")
        seats = [s["id"] for s in initial["seats"] if not s["reserved"]][:2]
        if len(seats) != 2:
            raise RuntimeError("São necessários dois assentos livres")
        report["stop_output"] = compose("stop", "consumer")
        stopped = True
        rows = [http(args.url, "/api/reservations", dict(name=f"Teste de falha {i+1}", seat=s))
                for i, s in enumerate(seats)]
        ids = {r["id"] for r in rows}
        pending = [r for r in http(args.url, "/api/state")["reservations"] if r["id"] in ids]
        report["while_stopped"] = pending
        assert len(pending) == 2 and all(r["receipt_id"] is None for r in pending)
        report["start_output"] = compose("start", "consumer")
        stopped = False
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            state = http(args.url, "/api/state")
            recovered = [r for r in state["reservations"] if r["id"] in ids]
            if len(recovered) == 2 and all(r["receipt_id"] for r in recovered):
                break
            time.sleep(.3)
        else:
            raise RuntimeError("Comprovantes não emitidos em 60 segundos")
        report["after_recovery"] = recovered
        report["audit"] = json.loads(compose("exec", "-T", "api", "python", "-m", "scripts.audit"))
        audit = report["audit"]
        assert audit["duplicate_seats"] == audit["duplicate_receipts"] == 0
        assert audit["reservations"] == len(initial["reservations"]) + 2
        assert len({r["receipt_id"] for r in recovered}) == 2
        report["status"] = "passed"
    except Exception as exc:
        report["error"] = str(exc)
        raise
    finally:
        if stopped:
            compose("start", "consumer")
        report["finished"] = datetime.now(timezone.utc).isoformat()
        (args.output / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        logs = compose("logs", "--no-color", "--since", since, "api", "consumer", "rabbitmq", "postgres")
        (args.output / "containers.log").write_text(logs, encoding="utf-8")
    print(f"Recuperação validada; evidências em {args.output}")
