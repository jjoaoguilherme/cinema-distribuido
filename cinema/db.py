import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone

from cinema.domain import SeatConflict

LOCK = threading.Lock()


def connect():
    conn = sqlite3.connect(os.getenv("DATABASE_PATH", "cinema.db"), timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS reservations (
            id TEXT PRIMARY KEY, name TEXT NOT NULL,
            seat TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL,
            receipt_id TEXT NOT NULL UNIQUE)""")


def reserve(name, seat):
    # Uma trava no processo protege a seção crítica; UNIQUE é a defesa no banco.
    with LOCK:
        try:
            with connect() as conn:
                row = dict(id=str(uuid.uuid4()), name=name, seat=seat,
                           created_at=datetime.now(timezone.utc).isoformat(),
                           receipt_id=str(uuid.uuid4()))
                conn.execute("INSERT INTO reservations VALUES (:id,:name,:seat,:created_at,:receipt_id)", row)
            return row
        except sqlite3.IntegrityError as exc:
            raise SeatConflict from exc


def reservations():
    with connect() as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM reservations ORDER BY seat")]
