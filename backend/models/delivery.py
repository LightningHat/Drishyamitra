from datetime import datetime

from .db import db


class DeliveryHistory(db.Model):
    __tablename__ = "delivery_history"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    # Nullable so history survives when a photo is deleted.
    photo_id = db.Column(db.Integer, db.ForeignKey("photos.id"), nullable=True)
    photo_name = db.Column(db.String(255))

    method = db.Column(db.String(20), nullable=False)    # 'Email' or 'WhatsApp'
    recipient = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(20), nullable=False)    # 'Success' or 'Failed'
    detail = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "photo_id": self.photo_id,
            "photo_name": self.photo_name,
            "method": self.method,
            "recipient": self.recipient,
            "status": self.status,
            "detail": self.detail,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }

    def __repr__(self):
        return f"<Delivery {self.method} to {self.recipient}>"
