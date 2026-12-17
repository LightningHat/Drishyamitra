import re

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import func

from models.db import db
from models.face import Face
from models.person import Person
from services.recognition_service import propagate_label
from services.search_service import search_photos
from utils.decorators import current_user_id

people_bp = Blueprint("people", __name__, url_prefix="/api/people")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _owned_person(person_id):
    return Person.query.filter_by(id=person_id, user_id=current_user_id()).first()


@people_bp.route("", methods=["GET"])
@jwt_required()
def list_people():
    people = Person.query.filter_by(user_id=current_user_id()).order_by(Person.name).all()
    return jsonify([p.to_dict() for p in people]), 200


@people_bp.route("/<int:person_id>", methods=["GET"])
@jwt_required()
def get_person(person_id):
    person = _owned_person(person_id)
    if not person:
        return jsonify({"error": "Person not found"}), 404
    photos = search_photos(current_user_id(), person_ids=[person.id])
    return jsonify({"person": person.to_dict(), "photos": [p.to_dict() for p in photos]}), 200


@people_bp.route("/<int:person_id>", methods=["PATCH"])
@jwt_required()
def update_person(person_id):
    """Rename (merges into an existing person of the same name) and/or set contact details."""
    person = _owned_person(person_id)
    if not person:
        return jsonify({"error": "Person not found"}), 404
    data = request.get_json(silent=True) or {}

    if "email" in data:
        email = (data.get("email") or "").strip()
        if email and not EMAIL_RE.match(email):
            return jsonify({"error": "Invalid email address"}), 400
        person.email = email or None
    if "phone" in data:
        phone = re.sub(r"[^\d+]", "", data.get("phone") or "")
        person.phone = phone or None

    merged_into = None
    if data.get("name"):
        name = " ".join(data["name"].split())[:100]
        other = Person.query.filter(
            Person.user_id == person.user_id, func.lower(Person.name) == name.lower(), Person.id != person.id
        ).first()
        if other:
            Face.query.filter_by(person_id=person.id).update({"person_id": other.id})
            other.email = other.email or person.email
            other.phone = other.phone or person.phone
            db.session.delete(person)
            merged_into = other
        else:
            person.name = name
    db.session.commit()

    result = merged_into or person
    propagate_label(result)
    return jsonify({"person": result.to_dict(), "merged": bool(merged_into)}), 200


@people_bp.route("/<int:person_id>", methods=["DELETE"])
@jwt_required()
def delete_person(person_id):
    """Forget a person: their faces become unlabeled; photos are kept."""
    person = _owned_person(person_id)
    if not person:
        return jsonify({"error": "Person not found"}), 404
    Face.query.filter_by(person_id=person.id).update({"person_id": None, "match_score": None})
    db.session.delete(person)
    db.session.commit()
    return jsonify({"message": "Person removed"}), 200
