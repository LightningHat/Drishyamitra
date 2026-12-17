import os
import uuid

from flask import Blueprint, current_app, jsonify, request, send_file
from flask_jwt_extended import jwt_required
from werkzeug.utils import secure_filename

from models.db import db
from models.delivery import DeliveryHistory
from models.photo import Photo
from services.image_utils import normalize_image
from services.processing_service import enqueue_photo
from services.search_service import resolve_people, search_photos
from utils.decorators import current_user_id

photo_bp = Blueprint("photos", __name__, url_prefix="/api/photos")


def _allowed(filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def _get_owned_photo(photo_id):
    return Photo.query.filter_by(id=photo_id, user_id=current_user_id()).first()


@photo_bp.route("", methods=["GET"])
@jwt_required()
def list_photos():
    """List photos. Optional filters: ?person=<id>&person=<id>&name=<name>&year=2023&q=diwali&status=done&unlabeled=1"""
    user_id = current_user_id()
    person_ids = [int(p) for p in request.args.getlist("person") if p.isdigit()]
    names = request.args.getlist("name")
    if names:
        people, _ = resolve_people(user_id, names)
        person_ids += [p.id for p in people]
        if len(people) < len(names):
            return jsonify([]), 200
    year = request.args.get("year", type=int)
    photos = search_photos(
        user_id,
        person_ids=person_ids,
        year=year,
        keyword=request.args.get("q") or None,
        status=request.args.get("status") or None,
        unlabeled=request.args.get("unlabeled") in ("1", "true"),
    )
    return jsonify([p.to_dict() for p in photos]), 200


@photo_bp.route("/stats", methods=["GET"])
@jwt_required()
def stats():
    from models.face import Face
    from models.person import Person

    user_id = current_user_id()
    photos = Photo.query.filter_by(user_id=user_id)
    faces = Face.query.join(Photo).filter(Photo.user_id == user_id)
    return jsonify({
        "photos": photos.count(),
        "processing": photos.filter(Photo.status.in_(["pending", "processing"])).count(),
        "failed": photos.filter(Photo.status == "failed").count(),
        "faces": faces.count(),
        "unlabeled_faces": faces.filter(Face.person_id.is_(None)).count(),
        "people": Person.query.filter_by(user_id=user_id).count(),
        "deliveries": DeliveryHistory.query.filter_by(user_id=user_id).count(),
    }), 200


@photo_bp.route("/upload", methods=["POST"])
@jwt_required()
def upload_photo():
    """Upload one or many photos (form field 'file' or 'files'); AI processing runs in the background."""
    user_id = current_user_id()
    files = request.files.getlist("files") + request.files.getlist("file")
    files = [f for f in files if f and f.filename]
    if not files:
        return jsonify({"error": "No file uploaded"}), 400

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    tags = (request.form.get("tags") or "").strip() or None

    created, rejected = [], []
    for file in files:
        original = file.filename
        if not _allowed(original):
            rejected.append({"filename": original, "error": "Unsupported file type"})
            continue
        safe = secure_filename(original) or "photo"
        ext = safe.rsplit(".", 1)[-1].lower() if "." in safe else "jpg"
        stored = f"user_{user_id}_{uuid.uuid4().hex[:12]}.{ext}"
        path = os.path.join(upload_dir, stored)
        file.save(path)
        try:
            width, height, taken_at = normalize_image(path)
        except Exception:
            os.remove(path)
            rejected.append({"filename": original, "error": "File is not a valid image"})
            continue

        photo = Photo(
            filename=stored,
            original_name=original[:255],
            filepath=path,
            user_id=user_id,
            width=width,
            height=height,
            taken_at=taken_at,
            tags=tags,
            status="pending",
        )
        db.session.add(photo)
        db.session.commit()
        created.append(photo)

    for photo in created:
        enqueue_photo(photo.id)

    if not created:
        return jsonify({"error": "No valid images uploaded", "rejected": rejected}), 400

    body = {
        "message": f"Uploaded {len(created)} photo(s). AI processing started in background.",
        "photos": [p.to_dict(include_faces=False) for p in created],
        "rejected": rejected,
        "status": "processing",
    }
    if len(created) == 1:
        body["photo_id"] = created[0].id  # backwards compatible with the v0 API
    return jsonify(body), 202


@photo_bp.route("/<int:photo_id>", methods=["GET"])
@jwt_required()
def get_photo(photo_id):
    photo = _get_owned_photo(photo_id)
    if not photo:
        return jsonify({"error": "Photo not found"}), 404
    return jsonify(photo.to_dict()), 200


@photo_bp.route("/<int:photo_id>", methods=["PATCH"])
@jwt_required()
def update_photo(photo_id):
    photo = _get_owned_photo(photo_id)
    if not photo:
        return jsonify({"error": "Photo not found"}), 404
    data = request.get_json(silent=True) or {}
    if "tags" in data:
        photo.tags = (data.get("tags") or "").strip()[:1000] or None
    db.session.commit()
    return jsonify(photo.to_dict()), 200


@photo_bp.route("/<int:photo_id>", methods=["DELETE"])
@jwt_required()
def delete_photo(photo_id):
    photo = _get_owned_photo(photo_id)
    if not photo:
        return jsonify({"error": "Photo not found"}), 404
    DeliveryHistory.query.filter_by(photo_id=photo.id).update({"photo_id": None})
    path = photo.filepath
    db.session.delete(photo)
    db.session.commit()
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except OSError:
        pass
    return jsonify({"message": "Photo deleted"}), 200


@photo_bp.route("/<int:photo_id>/file", methods=["GET"])
@jwt_required()
def photo_file(photo_id):
    """Serve the image. Accepts the JWT in the Authorization header or ?jwt= (for <img> tags)."""
    photo = _get_owned_photo(photo_id)
    if not photo or not os.path.exists(photo.filepath):
        return jsonify({"error": "Photo not found"}), 404
    download = request.args.get("download") in ("1", "true")
    return send_file(
        photo.filepath,
        as_attachment=download,
        download_name=photo.original_name or photo.filename,
        max_age=3600,
    )


@photo_bp.route("/<int:photo_id>/reprocess", methods=["POST"])
@jwt_required()
def reprocess(photo_id):
    photo = _get_owned_photo(photo_id)
    if not photo:
        return jsonify({"error": "Photo not found"}), 404
    photo.status = "pending"
    photo.error = None
    db.session.commit()
    enqueue_photo(photo.id)
    return jsonify({"message": "Re-processing started", "photo": photo.to_dict(include_faces=False)}), 202
