import os
import json
import subprocess
import sys
import threading
import time
from urllib.parse import unquote, urlsplit

import pytest
import psycopg

from werkzeug.serving import make_server

from cinema.app import create_app
from cinema import db
from scripts.concurrency import race
from cinema.publisher import publish_one
from cinema.messaging import QUEUE, connect_broker


@pytest.fixture
def database(monkeypatch):
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL ausente: PostgreSQL real necessário")
    if url == os.getenv("DATABASE_URL"):
        pytest.fail("O banco de teste deve ser diferente do banco da aplicação")
    monkeypatch.setenv("DATABASE_URL", url)
    db.init_db()
    # Limpa SOMENTE o banco de teste explicitamente escolhido pelo operador.
    with db.connect() as conn:
        conn.execute("TRUNCATE reservations CASCADE")
    yield


def test_http_race_and_persistence(database):
    server = make_server("127.0.0.1", 0, create_app(), threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        result = race(f"http://127.0.0.1:{server.server_port}", "A1")
        assert (result["accepted"], result["conflicts"], result["errors"]) == (1, 19, 0)
        # Uma nova aplicação lê os dados persistidos no PostgreSQL.
        state = create_app().test_client().get("/api/state").json
        assert len(state["reservations"]) == 1
        assert sum(s["reserved"] for s in state["seats"]) == 1
        assert len(db.reservations()) == 1
        with db.connect() as conn:
            assert conn.execute("SELECT count(*) AS n FROM outbox").fetchone()["n"] == 1
            assert conn.execute("SELECT count(*) AS n FROM receipts").fetchone()["n"] == 0
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_invalid_input(database):
    client = create_app().test_client()
    for data in [None, [], {}, {"name": " ", "seat": "A1"},
                 {"name": "Ana", "seat": "G1"}, {"name": 2, "seat": "A1"}]:
        assert client.post("/api/reservations", json=data).status_code == 400


def test_atomic_outbox_rollback(database):
    # Falha SQL real no INSERT da outbox deve desfazer também a reserva.
    with db.connect() as conn:
        conn.execute("ALTER TABLE outbox ADD CONSTRAINT test_failure CHECK (false) NOT VALID")
    try:
        with pytest.raises(psycopg.errors.CheckViolation):
            db.reserve("Ana", "A1")
        assert db.reservations() == []
    finally:
        with db.connect() as conn:
            conn.execute("ALTER TABLE outbox DROP CONSTRAINT test_failure")


def test_database_unique_and_receipt_idempotency(database):
    row = db.reserve("Ana", "A1")
    with pytest.raises(psycopg.errors.UniqueViolation):
        with db.connect() as conn:
            conn.execute("INSERT INTO reservations(id,name,seat) VALUES ('other','Bia','A1')")
    assert db.save_receipt(row["id"]) is True
    assert db.save_receipt(row["id"]) is False
    with db.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM receipts").fetchone()["n"] == 1


@pytest.fixture
def broker(database, monkeypatch):
    url = os.getenv("TEST_RABBITMQ_URL")
    if not url:
        pytest.skip("TEST_RABBITMQ_URL ausente: RabbitMQ real necessário")
    vhost = unquote(urlsplit(url).path.lstrip("/"))
    if url == os.getenv("RABBITMQ_URL") or not vhost.endswith("-test"):
        pytest.fail("Use um vhost dedicado com sufixo -test, diferente da aplicação")
    monkeypatch.setenv("RABBITMQ_URL", url)
    connection, channel = connect_broker()
    channel.confirm_delivery()
    channel.queue_purge(QUEUE)
    yield connection, channel
    if connection.is_open:
        channel.queue_purge(QUEUE)
        connection.close()


def test_confirmed_publish_then_rollback_can_duplicate(broker):
    connection, channel = broker
    row = db.reserve("Ana", "A1")
    with db.connect() as conn:
        conn.execute("""ALTER TABLE outbox ADD CONSTRAINT test_failure
                     CHECK (published_at IS NULL) NOT VALID""")
    try:
        # Broker confirma, mas a marcação no banco falha: mensagem pode repetir.
        with pytest.raises(psycopg.errors.CheckViolation):
            publish_one(channel)
        with db.connect() as conn:
            assert conn.execute("SELECT published_at FROM outbox").fetchone()["published_at"] is None
    finally:
        with db.connect() as conn:
            conn.execute("ALTER TABLE outbox DROP CONSTRAINT test_failure")
    assert publish_one(channel)
    from cinema.consumer import process
    for _ in range(2):
        method, props, body = channel.basic_get(QUEUE, auto_ack=False)
        assert method is not None
        assert json.loads(body)["reservation_id"] == row["id"]
        process(channel, method, body)
    assert channel.queue_declare(QUEUE, durable=True).method.message_count == 0
    with db.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM receipts").fetchone()["n"] == 1


def test_unroutable_keeps_outbox_pending(broker):
    _, channel = broker
    db.reserve("Ana", "A1")
    channel.queue_delete(QUEUE)
    try:
        import pika
        with pytest.raises(pika.exceptions.UnroutableError):
            publish_one(channel)
        with db.connect() as conn:
            assert conn.execute("SELECT published_at FROM outbox").fetchone()["published_at"] is None
    finally:
        channel.queue_declare(QUEUE, durable=True)
    assert publish_one(channel)


def test_consumer_crash_after_commit_before_ack(broker, tmp_path):
    _, channel = broker
    row = db.reserve("Ana", "A1")
    assert publish_one(channel)
    crash_log, recovery_log = tmp_path / "crash.log", tmp_path / "recovery.log"
    command = [sys.executable, "-u", "-m", "cinema.consumer"]
    with crash_log.open("w", encoding="utf-8") as output:
        worker = subprocess.Popen(command, env=dict(os.environ, CRASH_AFTER_SAVE="1"),
                                  stdout=output, stderr=subprocess.STDOUT)
        try:
            assert worker.wait(timeout=30) == 70
        finally:
            if worker.poll() is None:
                worker.kill()
                worker.wait(timeout=10)
    before = db.reservations()[0]["receipt_id"]
    assert before
    with recovery_log.open("w", encoding="utf-8") as output:
        worker = subprocess.Popen(command, env=dict(os.environ, CRASH_AFTER_SAVE="0"),
                                  stdout=output, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                text = recovery_log.read_text(encoding="utf-8")
                if "novo=False redelivered=True" in text and "ack_enviado" in text:
                    break
                assert worker.poll() is None, text
                time.sleep(.1)
            else:
                pytest.fail(recovery_log.read_text(encoding="utf-8"))
        finally:
            worker.terminate()
            worker.wait(timeout=10)
    assert db.reservations()[0]["receipt_id"] == before
    with db.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM receipts WHERE reservation_id=%s",
                            (row["id"],)).fetchone()["n"] == 1
