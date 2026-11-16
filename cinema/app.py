from flask import Flask, jsonify, render_template, request
import psycopg
import threading

from cinema import db
from cinema.domain import SEATS, SeatConflict, validate_reservation
from cinema.simulation import benchmark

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
        if not SIMULATION_LOCK.acquire(blocking=False):
            return jsonify(error="Uma simulação já está em andamento. Aguarde."), 409
        try:
            # Retrato único, sem manter transação aberta durante o cálculo.
            occupied = {row["seat"] for row in db.reservations()}
            return jsonify(benchmark([s for s in SEATS if s not in occupied]))
        finally:
            SIMULATION_LOCK.release()

    return app
