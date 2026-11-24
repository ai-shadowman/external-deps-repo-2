import logging

from shipping_notifier.events import ORDER_CANCELLED

log = logging.getLogger(__name__)


def build_notice(event):
    if event.event_type == ORDER_CANCELLED:
        return "Order %s for customer %s was cancelled; its shipment is stopped." % (
            event.order_id,
            event.customer_id,
        )
    return "Order %s for customer %s is being prepared for shipping: %d item(s), total %d.%02d." % (
        (event.order_id, event.customer_id, event.item_count) + divmod(event.total_cents, 100)
    )


class Notifier(object):
    """Stands in for an email sender: the notice only goes to the log."""

    def notify(self, event):
        notice = build_notice(event)
        log.info(notice)
        return notice
