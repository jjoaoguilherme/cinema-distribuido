"""Configuração comum do broker; as conexões nunca são compartilhadas entre threads."""
import os

import pika

QUEUE = "cinema.receipts"


def connect_broker():
    params = pika.URLParameters(os.environ["RABBITMQ_URL"])
    params.heartbeat = 30
    params.blocked_connection_timeout = 5
    params.socket_timeout = 5
    params.stack_timeout = 10
    params.connection_attempts = 1
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.queue_declare(queue=QUEUE, durable=True)
    return connection, channel
