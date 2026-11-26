import pytest

from cinema import app as app_module
from cinema import presentation


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(app_module.db, "init_db", lambda: None)
    return app_module.create_app().test_client()


def test_page_and_historical_files_do_not_need_a_live_database(client):
    response = client.get("/")
    assert response.status_code == 200
    assert 'id="failure-panel"' in response.text
    assert 'id="evidence-panel"' in response.text
    result = client.get("/api/presentation").json
    assert result["kind"] == "historical"
    assert result["benchmark"]["equivalent"] is True
    response = client.get("/presentation/files/parallel-code")
    assert response.status_code == 200
    assert response.mimetype == "text/plain"
    assert "ProcessPoolExecutor" in response.text
    assert response.headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize("path", ["/presentation/files/unknown", "/presentation/files/.env", "/presentation/files/..%2F.env"])
def test_file_viewer_rejects_unlisted_files(client, path):
    assert client.get(path).status_code == 404


def test_missing_historical_files_are_not_reported_as_success(client, monkeypatch, tmp_path):
    monkeypatch.setattr(presentation, "ROOT", tmp_path)
    result = client.get("/api/presentation").json
    assert result["tests"] is None
    assert result["benchmark"] is None
    assert result["failure"] is None
    assert all(not item["available"] for item in result["files"])
    assert client.get("/presentation/files/readme").status_code == 404


def test_audit_returns_live_counts_and_observation_time(client, monkeypatch):
    counts = dict(reservations=3, receipts=2, pending_receipts=1, pending_events=0, duplicate_seats=0, duplicate_receipts=0)
    monkeypatch.setattr(app_module, "audit", lambda: counts)
    response = client.get("/api/audit")
    assert response.status_code == 200
    assert response.json["counts"] == counts
    assert response.json["observed_at"].endswith("+00:00")


@pytest.mark.parametrize("options", [[], {"count": True}, {"count": 1000000}, {"repeats": 10}, {"repeats": "3"}])
def test_invalid_benchmark_options_do_not_start_a_calculation(client, options):
    assert client.post("/api/performance", json=options).status_code == 400


def test_selected_benchmark_options_reach_the_calculation(client, monkeypatch):
    monkeypatch.setattr(app_module.db, "reservations", lambda: [{"seat": "A1"}])
    received = {}

    def calculate(seats, **options):
        received.update(seats=seats, **options)
        return {"equivalent": True}

    monkeypatch.setattr(app_module, "benchmark", calculate)
    response = client.post("/api/performance", json={"count": 100, "repeats": 3})
    assert response.status_code == 200
    assert received["count"] == 100
    assert received["repeats"] == 3
    assert len(received["seats"]) == 47
    assert "A1" not in received["seats"]
    assert not app_module.SIMULATION_LOCK.locked()
