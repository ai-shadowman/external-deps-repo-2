import pytest

from shipping_notifier.events import parse_event
from shipping_notifier.web import create_app


@pytest.fixture
def client(store):
    return create_app(store).test_client()


def test_healthz(client):
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_shipments_lists_recorded_orders(client, store, make_body):
    store.record(parse_event(make_body()))
    store.record(parse_event(make_body(eventId="e-2", orderId="ORD-1002")))

    response = client.get("/shipments")

    assert response.status_code == 200
    shipments = response.get_json()["shipments"]
    assert [s["orderId"] for s in shipments] == ["ORD-1001", "ORD-1002"]
    assert shipments[0]["status"] == "PENDING"
    assert shipments[0]["itemCount"] == 3


def test_shipment_by_order(client, store, make_body):
    store.record(parse_event(make_body()))

    response = client.get("/shipments/ORD-1001")

    assert response.status_code == 200
    assert response.get_json()["orderId"] == "ORD-1001"


def test_unknown_order_is_404_json(client):
    response = client.get("/shipments/nope")

    assert response.status_code == 404
    assert response.get_json() == {"error": "shipment not found", "orderId": "nope"}
