from datetime import datetime

import bcrypt

from .db import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)

    # Role-based access control (user, photographer, admin)
    role = db.Column(db.String(20), default="user")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    photos = db.relationship("Photo", backref="owner", lazy=True, cascade="all, delete-orphan")
    people = db.relationship("Person", backref="created_by", lazy=True, cascade="all, delete-orphan")

    @staticmethod
    def _encode(password):
        # bcrypt only uses the first 72 bytes; truncate explicitly (newer bcrypt raises otherwise).
        return password.encode("utf-8")[:72]

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(self._encode(password), bcrypt.gensalt()).decode("utf-8")

    def check_password(self, password):
        if not password or not self.password_hash:
            return False
        try:
            return bcrypt.checkpw(self._encode(password), self.password_hash.encode("utf-8"))
        except ValueError:
            return False

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<User {self.username}>"
