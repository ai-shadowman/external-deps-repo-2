import json

import pytest

from shipping_notifier.store import ShipmentStore


def event_body(**overrides):
    """A contract-shaped message body; a value of None drops that field."""
    data = {
        "eventId": "6f1c1a52-8f0e-4a55-9d0b-2f6f6f1d4c11",
        "eventType": "ORDER_PLACED",
        "orderId": "ORD-1001",
        "customerId": "CUST-7",
        "items": [{"sku": "SKU-1", "quantity": 2}, {"sku": "SKU-2", "quantity": 1}],
        "totalCents": 1299,
        "occurredAt": "2026-11-24T15:04:05.000Z",
    }
    data.update(overrides)
    data = {key: value for key, value in data.items() if value is not None}
    return json.dumps(data).encode("utf-8")


@pytest.fixture
def make_body():
    return event_body


@pytest.fixture
def store():
    return ShipmentStore("sqlite://")
