import functools
import logging

import pika

from shipping_notifier.config import BINDING_KEY, EXCHANGE, PREFETCH_COUNT, QUEUE
from shipping_notifier.events import InvalidEvent, parse_event
from shipping_notifier.notifier import Notifier
from shipping_notifier.store import ShipmentStore

log = logging.getLogger(__name__)


def handle_delivery(channel, method, properties, body, store, notifier):
    try:
        event = parse_event(body)
    except InvalidEvent as exc:
        # Redelivery cannot fix a malformed body, so it is dropped, not requeued.
        log.warning("rejecting delivery %s: %s", method.delivery_tag, exc)
        channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
        return
    if store.record(event):
        notifier.notify(event)
    else:
        log.info("event %s already processed", event.event_id)
    channel.basic_ack(delivery_tag=method.delivery_tag)


def run(config):
    user, password = config.broker_credentials()
    store = ShipmentStore(config.db_url)
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(
            host=config.rabbitmq_host,
            port=config.rabbitmq_port,
            credentials=pika.PlainCredentials(user, password),
        )
    )
    try:
        channel = connection.channel()
        channel.exchange_declare(exchange=EXCHANGE, exchange_type="topic", durable=True)
        channel.queue_declare(queue=QUEUE, durable=True)
        channel.queue_bind(queue=QUEUE, exchange=EXCHANGE, routing_key=BINDING_KEY)
        channel.basic_qos(prefetch_count=PREFETCH_COUNT)
        channel.basic_consume(
            functools.partial(handle_delivery, store=store, notifier=Notifier()), queue=QUEUE
        )
        log.info("consuming %s from %s:%s", QUEUE, config.rabbitmq_host, config.rabbitmq_port)
        try:
            channel.start_consuming()
        except KeyboardInterrupt:
            channel.stop_consuming()
    finally:
        connection.close()
