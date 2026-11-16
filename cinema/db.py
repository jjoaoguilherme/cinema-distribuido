"""Persistência PostgreSQL: uma conexão e uma transação por operação."""
import os
from pathlib import Path
import uuid

import psycopg
from psycopg.rows import dict_row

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
            receipt_id = str(uuid.uuid4())
            conn.execute("INSERT INTO receipts(id,reservation_id) VALUES (%s,%s)",
                         (receipt_id, row["id"]))
            row["receipt_id"] = receipt_id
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
