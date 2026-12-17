import os

from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import jwt_required
from sqlalchemy import func

from models.db import db
from models.face import Face
from models.person import Person
from models.photo import Photo
from services.image_utils import face_thumbnail
from services.processing_service import process_photo
from services.recognition_service import propagate_label
from utils.decorators import current_user_id

face_bp = Blueprint("faces", __name__)


def _owned_face(face_id):
    return (
        Face.query.join(Photo, Face.photo_id == Photo.id)
        .filter(Face.id == face_id, Photo.user_id == current_user_id())
        .first()
    )


def _get_or_create_person(user_id, name):
    name = " ".join(name.split())[:100]
    person = Person.query.filter(Person.user_id == user_id, func.lower(Person.name) == name.lower()).first()
    if not person:
        person = Person(name=name, user_id=user_id)
        db.session.add(person)
        db.session.flush()
    return person


def _label(face, name=None, person_id=None):
    user_id = current_user_id()
    if person_id:
        person = Person.query.filter_by(id=person_id, user_id=user_id).first()
        if not person:
            return None, (jsonify({"error": "Person not found"}), 404)
    elif name and name.strip():
        person = _get_or_create_person(user_id, name)
    else:
        return None, (jsonify({"error": "A name or person_id is required"}), 400)

    previous = face.identity
    face.person_id = person.id
    face.match_score = None  # manual label
    db.session.commit()
    # Clean up a person left with no faces after a relabel
    if previous and previous.id != person.id and not previous.faces:
        db.session.delete(previous)
        db.session.commit()
    auto = propagate_label(person)
    return person, auto


@face_bp.route("/api/faces/process/<int:photo_id>", methods=["POST"])
@jwt_required()
def process_faces(photo_id):
    """Run the AI pipeline synchronously for one photo (useful for debugging)."""
    photo = Photo.query.filter_by(id=photo_id, user_id=current_user_id()).first()
    if not photo:
        return jsonify({"error": "Photo not found"}), 404
    message = process_photo(photo.id)
    photo = db.session.get(Photo, photo_id)
    status = 200 if photo.status == "done" else 500
    return jsonify({"message": message, "photo": photo.to_dict()}), status


@face_bp.route("/api/faces/<int:face_id>/label", methods=["POST"])
@jwt_required()
def label_face(face_id):
    face = _owned_face(face_id)
    if not face:
        return jsonify({"error": "Face not found"}), 404
    data = request.get_json(silent=True) or {}
    person, result = _label(face, name=data.get("name"), person_id=data.get("person_id"))
    if person is None:
        return result
    return jsonify({
        "message": f"Labeled as {person.name}" + (f"; auto-labeled {result} similar face(s)" if result else ""),
        "person": person.to_dict(),
        "auto_labeled": result,
        "face": face.to_dict(),
    }), 200


@face_bp.route("/api/people/label", methods=["POST"])
@jwt_required()
def label_face_legacy():
    """v0 endpoint used by the original frontend: {face_id, name}."""
    data = request.get_json(silent=True) or {}
    face_id = data.get("face_id")
    if not face_id:
        return jsonify({"error": "face_id is required"}), 400
    return label_face(int(face_id))


@face_bp.route("/api/faces/<int:face_id>/label", methods=["DELETE"])
@jwt_required()
def unlabel_face(face_id):
    face = _owned_face(face_id)
    if not face:
        return jsonify({"error": "Face not found"}), 404
    person = face.identity
    face.person_id = None
    face.match_score = None
    db.session.commit()
    if person and not person.faces:
        db.session.delete(person)
        db.session.commit()
    return jsonify({"message": "Label removed", "face": face.to_dict()}), 200


@face_bp.route("/api/faces/<int:face_id>", methods=["DELETE"])
@jwt_required()
def delete_face(face_id):
    """Remove a wrong detection (e.g. a poster or a false positive)."""
    face = _owned_face(face_id)
    if not face:
        return jsonify({"error": "Face not found"}), 404
    person = face.identity
    db.session.delete(face)
    db.session.commit()
    if person and not person.faces:
        db.session.delete(person)
        db.session.commit()
    return jsonify({"message": "Face removed"}), 200


@face_bp.route("/api/faces/<int:face_id>/thumbnail", methods=["GET"])
@jwt_required()
def face_thumb(face_id):
    face = _owned_face(face_id)
    if not face or not os.path.exists(face.source_photo.filepath):
        return jsonify({"error": "Face not found"}), 404
    try:
        buf = face_thumbnail(face.source_photo.filepath, face.box or {})
    except Exception as exc:
        return jsonify({"error": f"Could not render thumbnail: {exc}"}), 500
    return send_file(buf, mimetype="image/jpeg", max_age=3600)


@face_bp.route("/api/faces/unlabeled", methods=["GET"])
@jwt_required()
def unlabeled_faces():
    faces = (
        Face.query.join(Photo, Face.photo_id == Photo.id)
        .filter(Photo.user_id == current_user_id(), Face.person_id.is_(None))
        .order_by(Face.id.desc())
        .limit(request.args.get("limit", 100, type=int))
        .all()
    )
    return jsonify([f.to_dict() for f in faces]), 200
