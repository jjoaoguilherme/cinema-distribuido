"""Somente leitura: contagens reais para verificar recuperação e duplicidade."""
import json

from cinema import db


def audit():
    with db.connect() as conn:
        return conn.execute("""SELECT
            (SELECT count(*) FROM reservations) AS reservations,
            (SELECT count(*) FROM receipts) AS receipts,
            (SELECT count(*) FROM reservations r LEFT JOIN receipts c
                ON c.reservation_id=r.id WHERE c.id IS NULL) AS pending_receipts,
            (SELECT count(*) FROM (SELECT seat FROM reservations GROUP BY seat
                HAVING count(*)>1) x) AS duplicate_seats,
            (SELECT count(*) FROM (SELECT reservation_id FROM receipts GROUP BY reservation_id
                HAVING count(*)>1) x) AS duplicate_receipts,
            (SELECT count(*) FROM outbox WHERE published_at IS NULL) AS pending_events
        """).fetchone()


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
