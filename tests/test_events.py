from datetime import datetime

import pytest

from shipping_notifier.events import InvalidEvent, parse_event

FIELDS = ["eventId", "eventType", "orderId", "customerId", "items", "totalCents", "occurredAt"]


def test_contract_shaped_body_parses(make_body):
    event = parse_event(make_body())

    assert event.event_id == "6f1c1a52-8f0e-4a55-9d0b-2f6f6f1d4c11"
    assert event.event_type == "ORDER_PLACED"
    assert event.order_id == "ORD-1001"
    assert event.customer_id == "CUST-7"
    assert [(item.sku, item.quantity) for item in event.items] == [("SKU-1", 2), ("SKU-2", 1)]
    assert event.total_cents == 1299
    assert event.occurred_at == datetime(2026, 11, 24, 15, 4, 5)


def test_occurred_at_is_normalised_to_utc(make_body):
    event = parse_event(make_body(occurredAt="2026-11-24T17:04:05.000+02:00"))

    assert event.occurred_at == datetime(2026, 11, 24, 15, 4, 5)


@pytest.mark.parametrize("body", [b"not json", b"", b"\xff\xfe", b"[1, 2]", b'"text"', b"[" * 100000])
def test_body_that_is_not_a_json_object_is_invalid(body):
    with pytest.raises(InvalidEvent):
        parse_event(body)


@pytest.mark.parametrize("field", FIELDS)
def test_missing_field_is_invalid(make_body, field):
    with pytest.raises(InvalidEvent) as raised:
        parse_event(make_body(**{field: None}))

    assert field in str(raised.value)


@pytest.mark.parametrize(
    "overrides",
    [
        {"eventId": 42},
        {"orderId": ["ORD-1001"]},
        {"customerId": 7},
        {"totalCents": "1299"},
        {"totalCents": True},
        {"totalCents": 12.5},
        {"items": {"sku": "SKU-1", "quantity": 1}},
        {"items": ["SKU-1"]},
        {"items": [{"sku": "SKU-1"}]},
        {"items": [{"sku": 1, "quantity": 1}]},
        {"items": [{"sku": "SKU-1", "quantity": "2"}]},
        {"occurredAt": 1795532645},
    ],
)
def test_wrongly_typed_field_is_invalid(make_body, overrides):
    with pytest.raises(InvalidEvent):
        parse_event(make_body(**overrides))


@pytest.mark.parametrize(
    "overrides",
    [
        {"totalCents": -1},
        {"totalCents": 2 ** 63},
        {"items": [{"sku": "SKU-1", "quantity": 0}]},
        {"items": [{"sku": "SKU-1", "quantity": 2 ** 31}]},
    ],
)
def test_out_of_range_number_is_invalid(make_body, overrides):
    with pytest.raises(InvalidEvent):
        parse_event(make_body(**overrides))


def test_unknown_event_type_is_invalid(make_body):
    with pytest.raises(InvalidEvent):
        parse_event(make_body(eventType="ORDER_SHIPPED"))


@pytest.mark.parametrize("value", ["yesterday", "2026-13-45T00:00:00Z", ""])
def test_unparseable_occurred_at_is_invalid(make_body, value):
    with pytest.raises(InvalidEvent):
        parse_event(make_body(occurredAt=value))
