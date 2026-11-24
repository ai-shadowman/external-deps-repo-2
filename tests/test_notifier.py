import logging

from shipping_notifier.events import parse_event
from shipping_notifier.notifier import Notifier, build_notice


def test_notice_carries_order_id_and_item_count(make_body):
    notice = build_notice(parse_event(make_body()))

    assert "ORD-1001" in notice
    assert "3 item(s)" in notice
    assert "12.99" in notice


def test_cancellation_notice_names_the_order(make_body):
    notice = build_notice(parse_event(make_body(eventType="ORDER_CANCELLED")))

    assert "ORD-1001" in notice
    assert "cancelled" in notice


def test_notify_writes_the_notice_to_the_log(make_body, caplog):
    with caplog.at_level(logging.INFO, logger="shipping_notifier.notifier"):
        notice = Notifier().notify(parse_event(make_body()))

    assert notice in caplog.text
