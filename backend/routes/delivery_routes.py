import re

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from models.delivery import DeliveryHistory
from models.photo import Photo
from services.delivery_tracker import log_delivery_activity
from services.email_service import email_configured, send_photo_email
from services.whatsapp_service import normalize_phone, send_whatsapp_with_retry, whatsapp_status
from utils.decorators import current_user_id

delivery_bp = Blueprint("delivery", __name__, url_prefix="/api/delivery")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_PHOTOS_PER_DELIVERY = 25


def _photos_from_request(data):
    ids = data.get("photo_ids")
    if ids is None and data.get("photo_id") is not None:
        ids = [data.get("photo_id")]
    try:
        ids = [int(i) for i in (ids or [])]
    except (TypeError, ValueError):
        return None, (jsonify({"error": "photo_ids must be a list of integers"}), 400)
    if not ids:
        return None, (jsonify({"error": "At least one photo is required"}), 400)
    if len(ids) > MAX_PHOTOS_PER_DELIVERY:
        return None, (jsonify({"error": f"At most {MAX_PHOTOS_PER_DELIVERY} photos per delivery"}), 400)
    photos = Photo.query.filter(Photo.id.in_(ids), Photo.user_id == current_user_id()).all()
    if len(photos) != len(set(ids)):
        return None, (jsonify({"error": "Photo not found"}), 404)
    return photos, None


@delivery_bp.route("/whatsapp", methods=["POST"])
@jwt_required()
def share_via_whatsapp():
    """Body: {photo_ids: [..] | photo_id, phone: "919876543210", message?}"""
    user_id = current_user_id()
    data = request.get_json(silent=True) or {}
    phone = (data.get("phone") or "").strip()
    message = data.get("message") or "Sharing this memory with you via Drishyamitra!"
    if not phone:
        return jsonify({"error": "Phone number is required"}), 400
    if not 11 <= len(normalize_phone(phone)) <= 15:
        return jsonify({"error": "Invalid phone number (include the country code, e.g. 919876543210)"}), 400
    photos, err = _photos_from_request(data)
    if err:
        return err

    # Check once up front: if the service is down or not logged in, fail fast for every photo.
    service = whatsapp_status()
    if not service.get("ready"):
        detail = service.get("error") or (
            f"WhatsApp is not ready ({service.get('state', 'unknown')}). Scan the QR code in the WhatsApp service logs."
        )
        for photo in photos:
            log_delivery_activity(user_id, photo, "WhatsApp", phone, False, detail)
        return jsonify({"error": f"WhatsApp delivery failed: {detail}", "sent": 0, "failed": len(photos)}), 503

    results = []
    for i, photo in enumerate(photos):
        ok, detail = send_whatsapp_with_retry(
            phone, message if i == 0 else "", photo.filepath, filename=photo.original_name
        )
        entry = log_delivery_activity(user_id, photo, "WhatsApp", phone, ok, None if ok else detail)
        results.append({"photo_id": photo.id, "success": ok, "detail": detail, "log_id": entry.id if entry else None})

    sent = sum(r["success"] for r in results)
    body = {"sent": sent, "failed": len(results) - sent, "results": results}
    if sent == len(results):
        body["message"] = f"Sent {sent} photo(s) on WhatsApp"
        return jsonify(body), 200
    first_error = next(r["detail"] for r in results if not r["success"])
    body["error"] = f"WhatsApp delivery failed for {body['failed']} photo(s): {first_error}"
    return jsonify(body), 502 if sent == 0 else 207


@delivery_bp.route("/email", methods=["POST"])
@jwt_required()
def share_via_email():
    """Body: {photo_ids: [..] | photo_id, email, subject?, message?} - all photos in one email."""
    user_id = current_user_id()
    data = request.get_json(silent=True) or {}
    recipient = (data.get("email") or "").strip()
    if not EMAIL_RE.match(recipient):
        return jsonify({"error": "A valid recipient email is required"}), 400
    photos, err = _photos_from_request(data)
    if err:
        return err

    subject = data.get("subject") or f"{len(photos)} photo(s) shared with you via Drishyamitra"
    body_text = data.get("message") or "Hi! Sharing some memories with you. Sent with Drishyamitra."
    ok, detail = send_photo_email(
        recipient, subject, body_text, [(p.filepath, p.original_name or p.filename) for p in photos]
    )
    for photo in photos:
        log_delivery_activity(user_id, photo, "Email", recipient, ok, None if ok else detail)

    if ok:
        return jsonify({"message": f"Emailed {len(photos)} photo(s) to {recipient}", "sent": len(photos)}), 200
    return jsonify({"error": f"Email delivery failed: {detail}", "sent": 0}), 502


@delivery_bp.route("/history", methods=["GET"])
@jwt_required()
def history():
    limit = min(request.args.get("limit", 200, type=int), 1000)
    entries = (
        DeliveryHistory.query.filter_by(user_id=current_user_id())
        .order_by(DeliveryHistory.timestamp.desc(), DeliveryHistory.id.desc())
        .limit(limit)
        .all()
    )
    return jsonify([e.to_dict() for e in entries]), 200


@delivery_bp.route("/status", methods=["GET"])
@jwt_required()
def status():
    """Which delivery channels are usable right now (for the UI)."""
    return jsonify({"email": {"configured": email_configured()}, "whatsapp": whatsapp_status()}), 200
