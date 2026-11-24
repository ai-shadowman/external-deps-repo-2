import json

import six
from dateutil import parser as date_parser
from dateutil import tz

ORDER_PLACED = "ORDER_PLACED"
ORDER_CANCELLED = "ORDER_CANCELLED"
EVENT_TYPES = (ORDER_PLACED, ORDER_CANCELLED)
# The publisher's Java int / long; anything larger would overflow the SQLite column
# and crash the consumer on every redelivery.
MAX_QUANTITY = 2 ** 31 - 1
MAX_TOTAL_CENTS = 2 ** 63 - 1


class InvalidEvent(ValueError):
    pass


class OrderItem(object):
    def __init__(self, sku, quantity):
        self.sku = sku
        self.quantity = quantity


class OrderEvent(object):
    def __init__(self, event_id, event_type, order_id, customer_id, items, total_cents, occurred_at):
        self.event_id = event_id
        self.event_type = event_type
        self.order_id = order_id
        self.customer_id = customer_id
        self.items = items
        self.total_cents = total_cents
        self.occurred_at = occurred_at  # naive datetime in UTC

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items)


def _field(data, name, types, where="event"):
    if name not in data:
        raise InvalidEvent("%s is missing field %s" % (where, name))
    value = data[name]
    # bool is an int in Python; the contract wants real numbers.
    if isinstance(value, bool) or not isinstance(value, types):
        raise InvalidEvent("%s field %s has the wrong type" % (where, name))
    return value


def _bounded(data, name, low, high, where="event"):
    value = _field(data, name, six.integer_types, where)
    if not low <= value <= high:
        raise InvalidEvent("%s field %s is out of range" % (where, name))
    return value


def _parse_item(raw):
    if not isinstance(raw, dict):
        raise InvalidEvent("event field items must hold objects")
    return OrderItem(
        _field(raw, "sku", six.string_types, "item"),
        _bounded(raw, "quantity", 1, MAX_QUANTITY, "item"),
    )


def _parse_occurred_at(text):
    try:
        moment = date_parser.isoparse(text)
    except (ValueError, OverflowError) as exc:
        raise InvalidEvent("event field occurredAt is not a timestamp: %s" % exc)
    if moment.tzinfo is not None:
        moment = moment.astimezone(tz.tzutc()).replace(tzinfo=None)
    return moment


def parse_event(body):
    try:
        if isinstance(body, six.binary_type):
            body = body.decode("utf-8")
        data = json.loads(body)
    # ValueError covers UnicodeDecodeError and JSONDecodeError; RecursionError is absurd nesting.
    except (ValueError, RecursionError) as exc:
        raise InvalidEvent("body is not JSON: %s" % exc)
    if not isinstance(data, dict):
        raise InvalidEvent("body is not a JSON object")

    event_type = _field(data, "eventType", six.string_types)
    if event_type not in EVENT_TYPES:
        raise InvalidEvent("unknown eventType %r" % event_type)
    return OrderEvent(
        event_id=_field(data, "eventId", six.string_types),
        event_type=event_type,
        order_id=_field(data, "orderId", six.string_types),
        customer_id=_field(data, "customerId", six.string_types),
        items=[_parse_item(raw) for raw in _field(data, "items", list)],
        total_cents=_bounded(data, "totalCents", 0, MAX_TOTAL_CENTS),
        occurred_at=_parse_occurred_at(_field(data, "occurredAt", six.string_types)),
    )
