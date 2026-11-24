from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from shipping_notifier.events import ORDER_CANCELLED
from shipping_notifier.models import CANCELLED, PENDING, Base, ProcessedEvent, Shipment


class ShipmentStore(object):
    def __init__(self, db_url):
        self._engine = create_engine(db_url)
        Base.metadata.create_all(self._engine)
        # Rows are handed out after the session closes, so keep their values loaded.
        self._session = sessionmaker(bind=self._engine, expire_on_commit=False)

    def record(self, event):
        """Apply an event once. Returns False when its event_id was already seen."""
        session = self._session()
        try:
            if session.query(ProcessedEvent).get(event.event_id) is not None:
                return False
            session.add(
                ProcessedEvent(
                    event_id=event.event_id,
                    event_type=event.event_type,
                    order_id=event.order_id,
                    occurred_at=event.occurred_at,
                )
            )
            cancelled = event.event_type == ORDER_CANCELLED
            shipment = session.query(Shipment).filter_by(order_id=event.order_id).one_or_none()
            if shipment is None:
                # A cancel can overtake its order; store it cancelled so the late
                # ORDER_PLACED does not bring the shipment back.
                session.add(
                    Shipment(
                        order_id=event.order_id,
                        customer_id=event.customer_id,
                        item_count=event.item_count,
                        total_cents=event.total_cents,
                        status=CANCELLED if cancelled else PENDING,
                    )
                )
            elif cancelled:
                shipment.status = CANCELLED
            session.commit()
            return True
        except IntegrityError:
            # Another consumer won the race. Same event: a duplicate. Same order,
            # other event: fail, so the broker redelivers and we apply it cleanly.
            session.rollback()
            if session.query(ProcessedEvent).get(event.event_id) is not None:
                return False
            raise
        finally:
            session.close()

    def list_shipments(self):
        session = self._session()
        try:
            return session.query(Shipment).order_by(Shipment.id).all()
        finally:
            session.close()

    def get_by_order(self, order_id):
        session = self._session()
        try:
            return session.query(Shipment).filter_by(order_id=order_id).one_or_none()
        finally:
            session.close()
