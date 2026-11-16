import os
import threading

import pytest

from werkzeug.serving import make_server

from cinema.app import create_app
from cinema import db
from scripts.concurrency import race


@pytest.fixture
def database(monkeypatch):
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL ausente: PostgreSQL real necessário")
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
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_invalid_input(database):
    client = create_app().test_client()
    for data in [None, [], {}, {"name": " ", "seat": "A1"},
                 {"name": "Ana", "seat": "G1"}, {"name": 2, "seat": "A1"}]:
        assert client.post("/api/reservations", json=data).status_code == 400
