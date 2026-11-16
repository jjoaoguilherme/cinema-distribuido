from flask import Flask, jsonify, render_template, request

from cinema import db
from cinema.domain import SEATS, SeatConflict, validate_reservation


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 4096
    db.init_db()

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
            return jsonify(db.reserve(name, seat)), 201
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        except SeatConflict:
            return jsonify(error="Este assento já foi reservado. Escolha outro."), 409

    return app
