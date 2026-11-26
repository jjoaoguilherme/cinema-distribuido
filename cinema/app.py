from datetime import datetime, timezone

from flask import Flask, Response, abort, jsonify, render_template, request
import psycopg
import threading

from cinema import db
from cinema.domain import SEATS, SeatConflict, validate_reservation
from cinema.simulation import benchmark
from cinema import presentation
from scripts.audit import audit

SIMULATION_LOCK = threading.Lock()


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 4096
    db.init_db()

    @app.errorhandler(psycopg.Error)
    def database_error(error):
        app.logger.error("banco_indisponivel erro=%s", type(error).__name__)
        return jsonify(error="Banco indisponível. Consulte as reservas antes de tentar novamente."), 503

    @app.get("/health")
    def health():
        with db.connect() as conn:
            conn.execute("SELECT 1")
        return jsonify(status="ok")

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/state")
    def state():
        rows = db.reservations()
        occupied = {row["seat"] for row in rows}
        return jsonify(seats=[dict(id=s, reserved=s in occupied) for s in SEATS],
                       reservations=rows)

    @app.get("/api/audit")
    def audit_state():
        return jsonify(counts=audit(), observed_at=datetime.now(timezone.utc).isoformat())

    @app.get("/api/presentation")
    def presentation_state():
        return jsonify(presentation.history())

    @app.get("/presentation/files/<key>")
    def presentation_file(key):
        if key not in presentation.FILES:
            abort(404)
        path = presentation.ROOT / presentation.FILES[key][1]
        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            abort(404)
        response = Response(content, mimetype="text/plain")
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.post("/api/reservations")
    def reserve():
        try:
            name, seat = validate_reservation(request.get_json(silent=True))
            row = db.reserve(name, seat)
            app.logger.info("reserva_confirmada reservation=%s seat=%s", row["id"], seat)
            return jsonify(row), 201
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        except SeatConflict:
            return jsonify(error="Este assento já foi reservado. Escolha outro."), 409

    @app.post("/api/performance")
    def performance():
        options = request.get_json(silent=True)
        if options is None:
            options = {}
        if not isinstance(options, dict):
            return jsonify(error="Envie as opções em um objeto JSON."), 400
        count = options.get("count", 20000)
        repeats = options.get("repeats", 1)
        if type(count) is not int or count not in (100, 20000) or type(repeats) is not int or repeats not in (1, 3):
            return jsonify(error="Escolha 100 ou 20.000 cenários e 1 ou 3 repetições."), 400
        if not SIMULATION_LOCK.acquire(blocking=False):
            return jsonify(error="Uma simulação já está em andamento. Aguarde."), 409
        try:

            occupied = {row["seat"] for row in db.reservations()}
            result = benchmark([s for s in SEATS if s not in occupied], count=count, repeats=repeats)
            result["environment"] = presentation.runtime_environment()
            result["observed_at"] = datetime.now(timezone.utc).isoformat()
            return jsonify(result)
        finally:
            SIMULATION_LOCK.release()

    return app
