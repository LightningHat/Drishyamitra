import logging

from models.db import db
from models.delivery import DeliveryHistory

logger = logging.getLogger(__name__)


def log_delivery_activity(user_id, photo, method, recipient, success, detail=None):
    """Record one delivery attempt (one row per photo)."""
    try:
        entry = DeliveryHistory(
            user_id=int(user_id),
            photo_id=photo.id if photo else None,
            photo_name=(photo.original_name or photo.filename) if photo else None,
            method=method,
            recipient=recipient,
            status="Success" if success else "Failed",
            detail=detail,
        )
        db.session.add(entry)
        db.session.commit()
        logger.info("Delivery logged: %s to %s [%s]", method, recipient, entry.status)
        return entry
    except Exception as exc:
        db.session.rollback()
        logger.error("Failed to log delivery: %s", exc)
        return None
