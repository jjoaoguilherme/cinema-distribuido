"""Análise de ocupação por grupos. Nenhuma função deste módulo grava reservas."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import multiprocessing
import os
import random
from statistics import mean
from time import perf_counter

from cinema.domain import SEATS


def process_limit(requested=None):
    available = os.process_cpu_count() or 1
    configured = int(os.getenv("SIMULATION_PROCESSES", "4")) if requested is None else requested
    if configured < 1:
        raise ValueError("O número de processos deve ser positivo.")
    return min(configured, available, 4)


def simulate(seed, initial_rows, groups):
    """Cada inteiro de 8 bits representa os assentos livres de uma fileira."""
    rng = random.Random(seed)
    rows = list(initial_rows)
    admitted = refused = 0
    for _ in range(groups):
        size = rng.randint(1, 5)
        first_row = rng.randrange(6)
        for offset in range(6):
            row = (first_row + offset) % 6
            # Interseção dos bits identifica todos os inícios de blocos contíguos.
            starts = rows[row]
            for shift in range(1, size):
                starts &= rows[row] >> shift
            if starts:
                first = (starts & -starts).bit_length() - 1
                rows[row] &= ~(((1 << size) - 1) << first)
                admitted += size
                break
        else:
            refused += size
    return admitted, refused


def batch(task):
    start, end, initial_rows, groups = task
    return [simulate(seed, initial_rows, groups) for seed in range(start, end)]


def row_masks(available_seats):
    if len(set(available_seats)) != len(available_seats) or any(s not in SEATS for s in available_seats):
        raise ValueError("Retrato de assentos inválido.")
    return tuple(sum(1 << (int(s[1]) - 1) for s in available_seats if s[0] == row)
                 for row in "ABCDEF")


def calculate(initial_rows, count, groups, seed, processes, parallel):
    if not parallel:
        return batch((seed, seed + count, initial_rows, groups))
    # Poucos lotes amortizam IPC; uma semente por cenário independe dos lotes.
    chunk = max(1, (count + processes * 4 - 1) // (processes * 4))
    tasks = [(start, min(start + chunk, seed + count), initial_rows, groups)
             for start in range(seed, seed + count, chunk)]
    # spawn também em Linux: seguro ao chamar a partir de uma thread da API.
    with ProcessPoolExecutor(max_workers=processes,
                             mp_context=multiprocessing.get_context("spawn")) as pool:
        return [result for part in pool.map(batch, tasks) for result in part]


def benchmark(available_seats, count=20000, groups=80, repeats=1, processes=None, seed=42):
    if not 1 <= count <= 1000000 or not 1 <= groups <= 500 or not 1 <= repeats <= 10:
        raise ValueError("Volume fora dos limites do experimento.")
    initial_rows = row_masks(available_seats)
    processes = process_limit(processes)
    runs = []
    for repetition in range(repeats):
        timings, results = {}, {}
        # Alterna ordem para reduzir viés de aquecimento.
        order = (False, True) if repetition % 2 == 0 else (True, False)
        for parallel in order:
            start = perf_counter()
            results[parallel] = calculate(initial_rows, count, groups, seed, processes, parallel)
            timings[parallel] = perf_counter() - start
        equivalent = results[False] == results[True]
        if not equivalent:
            raise RuntimeError("Resultados sequencial e paralelo divergentes.")
        digest = hashlib.sha256(json.dumps(results[False]).encode()).hexdigest()
        runs.append(dict(repetition=repetition + 1, sequential_s=timings[False],
                         parallel_s=timings[True], speedup=timings[False] / timings[True],
                         equivalent=equivalent, checksum=digest,
                         admitted_clients=sum(r[0] for r in results[False]),
                         refused_clients=sum(r[1] for r in results[False])))
    sequential = mean(r["sequential_s"] for r in runs)
    parallel = mean(r["parallel_s"] for r in runs)
    return dict(available_seats=list(available_seats), simulations=count, groups_per_simulation=groups,
                seed_start=seed, seed_end=seed + count - 1, processes=processes, repeats=repeats,
                sequential_s=sequential, parallel_s=parallel, speedup=sequential / parallel,
                equivalent=all(r["equivalent"] for r in runs), runs=runs,
                mean_admitted_clients=runs[0]["admitted_clients"] / count,
                mean_refused_clients=runs[0]["refused_clients"] / count)
