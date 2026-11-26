
import json
import logging
import threading

import pika

from cinema import db
from cinema.messaging import QUEUE, connect_broker

log = logging.getLogger(__name__)


def publish_one(channel):


    with db.connect() as conn:
        row = conn.execute("""SELECT id,payload FROM outbox WHERE published_at IS NULL
            ORDER BY created_at LIMIT 1 FOR UPDATE SKIP LOCKED""").fetchone()
        if row is None:
            return False
        channel.basic_publish(exchange="", routing_key=QUEUE, mandatory=True,
            body=json.dumps(row["payload"]).encode(),
            properties=pika.BasicProperties(delivery_mode=2, content_type="application/json",
                                            message_id=row["id"]))

        conn.execute("UPDATE outbox SET published_at=now() WHERE id=%s", (row["id"],))
    log.info("outbox_publicada event=%s", row["id"])
    return True


def run(stop):
    while not stop.is_set():
        connection = None
        try:
            connection, channel = connect_broker()
            channel.confirm_delivery()
            log.info("publicador_conectado")
            while not stop.is_set():
                found = publish_one(channel)
                connection.process_data_events(time_limit=0)
                if not found:
                    stop.wait(.5)
        except Exception as exc:

            log.warning("publicacao_pendente retry=2s erro=%s", type(exc).__name__)
            stop.wait(2)
        finally:
            if connection and connection.is_open:
                try:
                    connection.close()
                except pika.exceptions.AMQPError:
                    pass


def start_publisher(stop):
    thread = threading.Thread(target=run, args=(stop,), name="outbox", daemon=True)
    thread.start()
    return thread
