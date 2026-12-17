import json

from .db import db


class Face(db.Model):
    __tablename__ = "faces"

    id = db.Column(db.Integer, primary_key=True)
    photo_id = db.Column(db.Integer, db.ForeignKey("photos.id"), nullable=False, index=True)
    person_id = db.Column(db.Integer, db.ForeignKey("people.id"), nullable=True, index=True)

    # Facenet512 embedding stored as a JSON array of 512 floats
    embedding = db.Column(db.JSON, nullable=False)
    # JSON: {"x":..,"y":..,"w":..,"h":..} in original-image pixels
    location_data = db.Column(db.Text, nullable=False)
    confidence = db.Column(db.Float)
    match_score = db.Column(db.Float)  # similarity of the automatic match, if any

    age = db.Column(db.Integer)
    gender = db.Column(db.String(20))
    emotion = db.Column(db.String(20))

    @property
    def box(self):
        try:
            area = json.loads(self.location_data)
            return {k: area.get(k) for k in ("x", "y", "w", "h")}
        except (TypeError, ValueError):
            return None

    def to_dict(self):
        return {
            "id": self.id,
            "photo_id": self.photo_id,
            "person_id": self.person_id,
            "person_name": self.identity.name if self.identity else None,
            "box": self.box,
            "confidence": self.confidence,
            "match_score": self.match_score,
            "age": self.age,
            "gender": self.gender,
            "emotion": self.emotion,
        }
