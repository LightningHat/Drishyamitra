"""Runs the face pipeline for a stored photo and saves the results.

Used both by the Celery worker (tasks.py) and by the in-process thread pool fallback.
"""
import logging
from concurrent.futures import ThreadPoolExecutor

from flask import current_app

from models.db import db
from models.face import Face
from models.photo import Photo
from services.ai_service import process_image_pipeline
from services.recognition_service import identify_face

logger = logging.getLogger(__name__)

# One worker: DeepFace is CPU/memory heavy and serialized by a lock anyway.
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="face-pipeline")


def process_photo(photo_id):
    """Detect, embed and recognize faces in a photo. Must run inside an app context."""
    import json

    photo = db.session.get(Photo, photo_id)
    if not photo:
        return f"Photo {photo_id} not found"

    photo.status = "processing"
    photo.error = None
    db.session.commit()

    try:
        faces = process_image_pipeline(photo.filepath)
    except Exception as exc:
        logger.exception("AI processing failed for photo %s", photo_id)
        db.session.rollback()
        photo = db.session.get(Photo, photo_id)
        photo.status = "failed"
        photo.error = str(exc)[:500]
        db.session.commit()
        return f"AI processing failed for photo {photo_id}: {exc}"

    # Re-processing replaces earlier detections.
    Face.query.filter_by(photo_id=photo.id).delete()

    for face in faces:
        person, score = identify_face(face["embedding"], photo.user_id)
        db.session.add(
            Face(
                photo_id=photo.id,
                location_data=json.dumps(face["facial_area"]),
                embedding=face["embedding"],
                confidence=face.get("confidence"),
                age=face.get("age"),
                gender=face.get("gender"),
                emotion=face.get("emotion"),
                person_id=person.id if person else None,
                match_score=score if person else None,
            )
        )

    photo.status = "done"
    db.session.commit()
    return f"Processed photo {photo_id}: {len(faces)} face(s)"


def _run_in_thread(app, photo_id):
    with app.app_context():
        try:
            process_photo(photo_id)
        except Exception:
            logger.exception("Background processing crashed for photo %s", photo_id)
        finally:
            db.session.remove()


def enqueue_photo(photo_id):
    """Queue a photo for processing via Celery if enabled, else an in-process thread."""
    app = current_app._get_current_object()
    if app.config.get("USE_CELERY"):
        try:
            from tasks import process_photo_background

            process_photo_background.delay(photo_id)
            return "celery"
        except Exception as exc:
            logger.warning("Celery unavailable (%s); falling back to local thread", exc)
    if app.config.get("TESTING") and app.config.get("PROCESS_SYNC"):
        process_photo(photo_id)
        return "sync"
    _executor.submit(_run_in_thread, app, photo_id)
    return "thread"
