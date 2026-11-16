"""Carga HTTP real; cada execução ocupa um assento previamente livre."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from statistics import mean, median
import threading
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def race(url, seat, attempts=20):
    barrier = threading.Barrier(attempts)

    def attempt(i):
        request = Request(url.rstrip("/") + "/api/reservations",
                          data=json.dumps(dict(name=f"Disputa {i}", seat=seat)).encode(),
                          headers={"Content-Type": "application/json"}, method="POST")
        barrier.wait(timeout=30)
        started = perf_counter()
        try:
            with urlopen(request, timeout=30) as response:
                status = response.status
        except HTTPError as exc:
            status = exc.code
            exc.close()
        except (URLError, TimeoutError, OSError):
            status = 0
        return status, (perf_counter() - started) * 1000

    started = perf_counter()
    with ThreadPoolExecutor(max_workers=attempts) as pool:
        responses = list(pool.map(attempt, range(attempts)))
    times = sorted(t for _, t in responses)
    return dict(seat=seat, attempts=attempts,
                accepted=sum(s == 201 for s, _ in responses),
                conflicts=sum(s == 409 for s, _ in responses),
                errors=sum(s not in (201, 409) for s, _ in responses),
                elapsed_s=perf_counter() - started,
                latency_ms=dict(min=min(times), mean=mean(times), median=median(times),
                                p95=times[max(0, __import__('math').ceil(.95 * len(times)) - 1)],
                                max=max(times)),
                statuses=[s for s, _ in responses])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:5000")
    parser.add_argument("--seat", required=True)
    parser.add_argument("--attempts", type=int, choices=range(2, 49), default=20)
    args = parser.parse_args()
    result = race(args.url, args.seat, args.attempts)
    print(json.dumps(result, indent=2))
    if (result["accepted"], result["conflicts"], result["errors"]) != (1, args.attempts - 1, 0):
        raise SystemExit("Resultado diferente de 1 aceite e N-1 conflitos; verifique se o assento estava livre.")
