from shipping_notifier.events import parse_event
from shipping_notifier.models import CANCELLED, PENDING


def test_placed_order_creates_pending_shipment(store, make_body):
    assert store.record(parse_event(make_body())) is True

    shipment = store.get_by_order("ORD-1001")
    assert shipment.status == PENDING
    assert shipment.customer_id == "CUST-7"
    assert shipment.item_count == 3
    assert shipment.total_cents == 1299


def test_placed_then_cancelled_ends_cancelled(store, make_body):
    store.record(parse_event(make_body()))
    cancelled = make_body(eventId="cancel-1", eventType="ORDER_CANCELLED")

    assert store.record(parse_event(cancelled)) is True
    assert store.get_by_order("ORD-1001").status == CANCELLED
    assert len(store.list_shipments()) == 1


def test_same_event_id_twice_gives_one_row(store, make_body):
    event = parse_event(make_body())

    assert store.record(event) is True
    assert store.record(event) is False
    assert len(store.list_shipments()) == 1


def test_cancel_that_arrives_before_placed_stays_cancelled(store, make_body):
    store.record(parse_event(make_body(eventId="cancel-1", eventType="ORDER_CANCELLED")))
    store.record(parse_event(make_body()))

    assert store.get_by_order("ORD-1001").status == CANCELLED
    assert len(store.list_shipments()) == 1


def test_unknown_order_is_none(store):
    assert store.get_by_order("nope") is None
    assert store.list_shipments() == []
