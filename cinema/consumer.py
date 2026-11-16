"""Serviço separado: comprovante persistido antes do ack manual."""
import json
import logging
import os
import signal
import threading

import pika

from cinema import db
from cinema.messaging import QUEUE, connect_broker

log = logging.getLogger(__name__)


def process(channel, method, body):
    event = json.loads(body)
    if event.get("type") != "reservation.created":
        raise ValueError("Tipo de evento inválido")
    created = db.save_receipt(event["reservation_id"])
    log.info("comprovante_salvo reservation=%s novo=%s redelivered=%s",
             event["reservation_id"], created, method.redelivered)
    # Injeção explícita para comprovar a janela commit -> ack, apenas em teste.
    if created and os.getenv("CRASH_AFTER_SAVE") == "1":
        log.warning("falha_injetada_antes_ack reservation=%s", event["reservation_id"])
        logging.shutdown()
        os._exit(70)
    channel.basic_ack(delivery_tag=method.delivery_tag)
    log.info("ack_enviado reservation=%s", event["reservation_id"])


def run(stop):
    while not stop.is_set():
        connection = None
        try:
            connection, channel = connect_broker()
            channel.basic_qos(prefetch_count=1)
            log.info("consumidor_pronto")
            for method, properties, body in channel.consume(
                    QUEUE, auto_ack=False, inactivity_timeout=1):
                if stop.is_set():
                    break
                if method is not None:
                    process(channel, method, body)
        except Exception as exc:
            # Sem ack; fechar a conexão devolve a mensagem à fila.
            log.warning("consumo_interrompido retry=2s erro=%s", type(exc).__name__)
            stop.wait(2)
        finally:
            if connection and connection.is_open:
                try:
                    connection.close()
                except pika.exceptions.AMQPError:
                    pass


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    run(stop)
