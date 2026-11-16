"""Persistência PostgreSQL: uma conexão e uma transação por operação."""
import os
from pathlib import Path
import uuid

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from cinema.domain import SeatConflict


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row,
                           connect_timeout=5, options="-c statement_timeout=10000")


def init_db():
    with connect() as conn:
        conn.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))


def reserve(name, seat):
    try:
        with connect() as conn:
            row = conn.execute(
                "INSERT INTO reservations(id,name,seat) VALUES (%s,%s,%s) RETURNING *",
                (str(uuid.uuid4()), name, seat)).fetchone()
            event_id = str(uuid.uuid4())
            payload = dict(event_id=event_id, type="reservation.created",
                           reservation_id=row["id"])
            conn.execute("INSERT INTO outbox(id,reservation_id,payload) VALUES (%s,%s,%s)",
                         (event_id, row["id"], Jsonb(payload)))
            row["receipt_id"] = None
        return row
    except psycopg.errors.UniqueViolation as exc:
        if exc.diag.constraint_name == "reservations_seat_key":
            raise SeatConflict from exc
        raise


def reservations():
    with connect() as conn:
        return conn.execute("""SELECT r.*, c.id AS receipt_id, c.created_at AS receipt_created_at
            FROM reservations r LEFT JOIN receipts c ON c.reservation_id=r.id
            ORDER BY r.seat""").fetchall()


def save_receipt(reservation_id):
    """Commit antes do retorno; UNIQUE garante um comprovante por reserva."""
    receipt_id = str(uuid.uuid5(uuid.NAMESPACE_URL, "cinema:" + reservation_id))
    with connect() as conn:
        inserted = conn.execute("""INSERT INTO receipts(id,reservation_id) VALUES (%s,%s)
            ON CONFLICT (reservation_id) DO NOTHING RETURNING id""",
            (receipt_id, reservation_id)).fetchone()
    return inserted is not None
