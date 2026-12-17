from datetime import datetime

from .db import db


class Person(db.Model):
    __tablename__ = "people"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    # Contact details used for "send Priya her photos"
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    faces = db.relationship("Face", backref="identity", lazy=True)

    def to_dict(self, with_stats=True):
        data = {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if with_stats:
            photo_ids = {f.photo_id for f in self.faces}
            data["photo_count"] = len(photo_ids)
            data["face_count"] = len(self.faces)
            best = max(self.faces, key=lambda f: f.confidence or 0, default=None)
            data["cover_face_id"] = best.id if best else None
        return data
