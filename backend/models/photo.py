from datetime import datetime

from .db import db


class Photo(db.Model):
    __tablename__ = "photos"

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)        # stored (unique) file name
    original_name = db.Column(db.String(255))                     # name as uploaded
    filepath = db.Column(db.String(500), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    taken_at = db.Column(db.DateTime, nullable=True, index=True)  # from EXIF when available
    width = db.Column(db.Integer)
    height = db.Column(db.Integer)

    # pending -> processing -> done | failed
    status = db.Column(db.String(20), default="pending", nullable=False)
    error = db.Column(db.Text)

    # Free-text tags / event name (e.g. "Diwali 2022, Beach")
    tags = db.Column(db.Text)

    faces = db.relationship("Face", backref="source_photo", lazy=True, cascade="all, delete-orphan")

    @property
    def effective_date(self):
        return self.taken_at or self.upload_date

    def to_dict(self, include_faces=True):
        data = {
            "id": self.id,
            "filename": self.filename,
            "original_name": self.original_name or self.filename,
            "upload_date": self.upload_date.isoformat() if self.upload_date else None,
            "taken_at": self.taken_at.isoformat() if self.taken_at else None,
            "width": self.width,
            "height": self.height,
            "status": self.status,
            "error": self.error,
            "tags": self.tags or "",
            "face_count": len(self.faces),
            "people": sorted({f.identity.name for f in self.faces if f.identity}),
        }
        if include_faces:
            data["faces"] = [f.to_dict() for f in self.faces]
        return data
