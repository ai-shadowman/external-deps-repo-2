# shipping-notifier

A small Python 3.7 service that consumes order events from RabbitMQ, keeps one
shipment record per order in SQLite, writes a shipment notice to the log, and
serves the shipments over a read-only HTTP API.

## Where it fits

This repository is one of three that work together:

| Repository | App | Role |
|---|---|---|
| [single-repository-tester-has-external-deps](https://github.com/ai-shadowman/single-repository-tester-has-external-deps) | `orders-service`, Java 11 / Spring Boot 2.3 | Takes orders and publishes `ORDER_PLACED` / `ORDER_CANCELLED` events |
| [external-deps-repo-1](https://github.com/ai-shadowman/external-deps-repo-1) | `inventory-grpc`, Java 8 / grpc-java | Stock service and client library compiled into `orders-service` |
| [external-deps-repo-2](https://github.com/ai-shadowman/external-deps-repo-2) (this one) | `shipping-notifier`, Python 3.7 | Consumes the order events |

It shares no code with the other two. The only coupling is the message
contract that `orders-service` publishes:

- topic exchange `orders.events` (durable), routing keys `order.placed` and
  `order.cancelled`
- this service binds the durable queue `shipping.notifier` with `order.*`
- JSON body, UTF-8, persistent delivery:

```json
{
  "eventId": "uuid",
  "eventType": "ORDER_PLACED",
  "orderId": "string",
  "customerId": "string",
  "items": [{"sku": "string", "quantity": 1}],
  "totalCents": 1299,
  "occurredAt": "2026-11-24T15:04:05.000Z"
}
```

## Behavior

- `ORDER_PLACED` creates a `PENDING` shipment, and `ORDER_CANCELLED` marks that
  order's shipment `CANCELLED`. A cancel that arrives before its order is
  stored as `CANCELLED`, and the order that follows does not reopen it.
- Each `eventId` is applied once. A redelivered event is acked and changes
  nothing.
- A body that is not JSON, is missing a field, has a field of the wrong type
  or out of range, has an unknown `eventType`, or has an unparseable
  `occurredAt` is rejected without requeue. The consumer then keeps running.
- Acks are manual and the prefetch count is 10.

## Layout

| Module | Purpose |
|---|---|
| `shipping_notifier/events.py` | Parses and validates the message contract |
| `shipping_notifier/models.py`, `store.py` | SQLAlchemy 1.3 declarative models and the idempotent store |
| `shipping_notifier/consumer.py` | pika `BlockingConnection` consumer |
| `shipping_notifier/notifier.py` | Builds the shipment notice and logs it (sends no email) |
| `shipping_notifier/web.py` | Flask app: `GET /healthz`, `GET /shipments`, `GET /shipments/<order_id>` |
| `shipping_notifier/config.py` | Settings from environment variables |
| `shipping_notifier/__main__.py` | `python -m shipping_notifier consume\|web` |

## Configuration

| Variable | Default |
|---|---|
| `RABBITMQ_HOST` | `localhost` |
| `RABBITMQ_PORT` | `5672` |
| `RABBITMQ_USER` | none, required for `consume` |
| `RABBITMQ_PASSWORD` | none, required for `consume` |
| `SHIPPING_DB_URL` | `sqlite:///shipping.db` |
| `SHIPPING_WEB_HOST` | `127.0.0.1` |
| `SHIPPING_WEB_PORT` | `8080` |

## Build and test

Run the build and tests in a Python 3.7 container. The tests need no broker:

```sh
podman run --rm -v "$PWD":/w -w /w python:3.7-slim \
  sh -c "pip install -q -r requirements.txt && python -m compileall -q shipping_notifier && pytest -q"
```

To run the service, install the pins and start either process:

```sh
pip install -r requirements.txt
RABBITMQ_USER=... RABBITMQ_PASSWORD=... python -m shipping_notifier consume
python -m shipping_notifier web
```

## Pinned versions

The versions are deliberately dated and pinned exactly. Python 3.7 itself is
past end of life.

| Package | Version |
|---|---|
| pika | 0.13.1 (pre-1.0 `basic_consume` signature) |
| Flask | 1.1.4 |
| Werkzeug | 1.0.1 |
| Jinja2 | 2.11.3 |
| MarkupSafe | 1.1.1 |
| itsdangerous | 1.1.0 |
| click | 7.1.2 |
| SQLAlchemy | 1.3.24 (`declarative_base`, `Query.get`) |
| python-dateutil | 2.8.1 |
| six | 1.15.0 |
| pytest | 5.4.3 |

`requirements.txt` is the full `pip freeze` from a `python:3.7-slim`
container, transitive packages included. `setup.py` pins the direct
dependencies and Flask's companions, because Flask 1.1.4 accepts newer
MarkupSafe releases that break Jinja2 2.11.3. No version was changed from the
original plan.
