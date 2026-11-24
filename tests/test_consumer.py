from unittest import mock

import pika
import pytest
from pika.adapters.blocking_connection import BlockingChannel

from shipping_notifier import consumer
from shipping_notifier.config import Config, ConfigError


# Autospec against the installed pika, so a call the 0.13 API would refuse fails here too.
@pytest.fixture
def channel():
    return mock.create_autospec(BlockingChannel, instance=True)


@pytest.fixture
def method():
    return mock.Mock(delivery_tag=17)


@pytest.fixture
def notifier():
    return mock.Mock()


def test_valid_body_is_recorded_notified_and_acked(channel, method, store, notifier, make_body):
    consumer.handle_delivery(channel, method, None, make_body(), store, notifier)

    channel.basic_ack.assert_called_once_with(delivery_tag=17)
    channel.basic_reject.assert_not_called()
    assert notifier.notify.call_count == 1
    assert store.get_by_order("ORD-1001") is not None


@pytest.mark.parametrize("body", [b"\x00garbage{", b'{"eventId": "only-this"}', b"[" * 100000])
def test_bad_body_is_rejected_without_requeue(channel, method, store, notifier, body):
    consumer.handle_delivery(channel, method, None, body, store, notifier)

    channel.basic_reject.assert_called_once_with(delivery_tag=17, requeue=False)
    channel.basic_ack.assert_not_called()
    notifier.notify.assert_not_called()
    assert store.list_shipments() == []


def test_consumer_keeps_working_after_a_bad_body(channel, method, store, notifier, make_body):
    consumer.handle_delivery(channel, method, None, b"garbage", store, notifier)
    consumer.handle_delivery(channel, method, None, make_body(), store, notifier)

    channel.basic_ack.assert_called_once_with(delivery_tag=17)


def test_duplicate_is_acked_but_not_stored_or_notified_again(channel, method, store, notifier, make_body):
    consumer.handle_delivery(channel, method, None, make_body(), store, notifier)
    consumer.handle_delivery(channel, method, None, make_body(), store, notifier)

    assert channel.basic_ack.call_count == 2
    channel.basic_reject.assert_not_called()
    assert notifier.notify.call_count == 1
    assert len(store.list_shipments()) == 1


def test_run_declares_the_contract_topology_and_consumes(channel):
    config = Config({"RABBITMQ_USER": "svc", "RABBITMQ_PASSWORD": "from-env", "SHIPPING_DB_URL": "sqlite://"})
    with mock.patch.object(pika, "BlockingConnection", autospec=True) as connect:
        connect.return_value.channel.return_value = channel
        consumer.run(config)

    channel.exchange_declare.assert_called_once_with(exchange="orders.events", exchange_type="topic", durable=True)
    channel.queue_declare.assert_called_once_with(queue="shipping.notifier", durable=True)
    channel.queue_bind.assert_called_once_with(
        queue="shipping.notifier", exchange="orders.events", routing_key="order.*"
    )
    channel.basic_qos.assert_called_once_with(prefetch_count=10)
    assert channel.basic_consume.call_args[1] == {"queue": "shipping.notifier"}
    channel.start_consuming.assert_called_once_with()
    connect.return_value.close.assert_called_once_with()


def test_run_refuses_to_connect_without_broker_credentials():
    with mock.patch.object(pika, "BlockingConnection", autospec=True) as connect:
        with pytest.raises(ConfigError):
            consumer.run(Config({"SHIPPING_DB_URL": "sqlite://"}))

    connect.assert_not_called()
