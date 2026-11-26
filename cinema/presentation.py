import json
import os
from pathlib import Path
import platform
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parent.parent
FILES = {
    "readme": ("Guia do projeto", "README.md"),
    "benchmark-report": ("Metodologia e resultados", "docs/benchmark.md"),
    "failures-report": ("Roteiro e resultados de falha", "docs/falhas.md"),
    "parallel-code": ("Algoritmo sequencial e paralelo", "cinema/simulation.py"),
    "reservation-code": ("Reservas, transações e idempotência", "cinema/db.py"),
    "schema-code": ("Tabelas e restrições", "cinema/schema.sql"),
    "publisher-code": ("Publicador da outbox", "cinema/publisher.py"),
    "consumer-code": ("Consumidor e ack", "cinema/consumer.py"),
    "compose": ("Serviços e volumes", "docker-compose.yml"),
    "simulation-results": ("Benchmark registrado em container", "artifacts/entrega-2/simulacao-container.json"),
    "race-results": ("Disputas registradas com PostgreSQL", "artifacts/entrega-2/concorrencia-postgres-ipv4.json"),
    "audit-results": ("Auditoria registrada", "artifacts/entrega-2/auditoria-final.json"),
    "failure-results": ("Parada e recuperação registradas", "artifacts/entrega-2/falha-isolada/result.json"),
    "failure-log": ("Logs da parada e recuperação", "artifacts/entrega-2/falha-isolada/containers.log"),
    "redelivery-log": ("Log de reentrega após commit", "artifacts/entrega-2/subprocessos/test_consumer_crash_after_comm0/recovery.log"),
    "integration-results": ("Testes de integração registrados", "artifacts/entrega-2/integracao.xml"),
    "persistence-results": ("Persistência dos volumes registrada", "artifacts/entrega-2/persistencia-volumes.json"),
    "review-tests": ("Testes de 26/11/2026: 32 aprovados", "artifacts/entrega-2/revisao-2026-11-26.xml"),
    "review-benchmark": ("Benchmark de 26/11/2026", "artifacts/entrega-2/revisao-2026-11-26-simulacao.json"),
    "review-recovery": ("Recuperação de 26/11/2026", "artifacts/entrega-2/revisao-2026-11-26-falha/result.json"),
    "review-recovery-log": ("Logs da recuperação de 26/11/2026", "artifacts/entrega-2/revisao-2026-11-26-falha/containers.log"),
}


def runtime_environment():
    return dict(python=platform.python_version(), os=platform.platform(),
                available_cpus=os.process_cpu_count(), logical_cpus=os.cpu_count())


def read_json(relative):
    try:
        return json.loads((ROOT / relative).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def history():
    base = "artifacts/entrega-2/"
    simulation = read_json(base + "simulacao-container.json")
    races = read_json(base + "concorrencia-postgres-ipv4.json")
    environment = read_json(base + "ambiente-docker.json")
    tests = None
    try:
        tree = ET.parse(ROOT / base / "integracao.xml").getroot()
        suite = tree if tree.tag == "testsuite" else tree.find("testsuite")
        if suite is not None:
            tests = {key: int(suite.get(key, "0")) for key in ("tests", "failures", "errors", "skipped")}
    except (OSError, ValueError, ET.ParseError):
        pass
    return {
        "kind": "historical",
        "recorded_at": environment.get("timestamp") if environment else None,
        "environment": {key: environment.get(key) for key in ("python", "postgres", "rabbitmq", "compose", "docker")} if environment else None,
        "benchmark": simulation.get("result") if simulation else None,
        "benchmark_environment": simulation.get("environment") if simulation else None,
        "races": races.get("results") if races else None,
        "audit": read_json(base + "auditoria-final.json"),
        "failure": read_json(base + "falha-isolada/result.json"),
        "persistence": (read_json(base + "persistencia-volumes.json") or {}).get("status"),
        "tests": tests,
        "files": [{"key": key, "title": title, "path": relative, "available": (ROOT / relative).is_file()}
                  for key, (title, relative) in FILES.items()],
    }
