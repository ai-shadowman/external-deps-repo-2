from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

PENDING = "PENDING"
CANCELLED = "CANCELLED"


def _iso(moment):
    return moment.isoformat() + "Z"


class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True)
    order_id = Column(String(64), nullable=False, unique=True)
    customer_id = Column(String(64), nullable=False)
    item_count = Column(Integer, nullable=False)
    total_cents = Column(Integer, nullable=False)
    status = Column(String(16), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "orderId": self.order_id,
            "customerId": self.customer_id,
            "itemCount": self.item_count,
            "totalCents": self.total_cents,
            "status": self.status,
            "createdAt": _iso(self.created_at),
            "updatedAt": _iso(self.updated_at),
        }


class ProcessedEvent(Base):
    """One row per eventId seen; what makes redelivery harmless."""

    __tablename__ = "processed_events"

    event_id = Column(String(64), primary_key=True)
    event_type = Column(String(32), nullable=False)
    order_id = Column(String(64), nullable=False)
    occurred_at = Column(DateTime, nullable=False)
