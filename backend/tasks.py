"""Celery worker entry point: `celery -A tasks worker --loglevel=info`.

Only used when USE_CELERY=true (docker-compose). Locally the API processes photos
in a background thread instead, so Redis is optional.
"""
from celery import Celery

from config import Config

celery = Celery(
    "drishyamitra",
    broker=Config.CELERY_BROKER_URL,
    backend=Config.CELERY_RESULT_BACKEND,
)
celery.conf.update(task_acks_late=True, worker_prefetch_multiplier=1, broker_connection_retry_on_startup=True)

_flask_app = None


def _app():
    global _flask_app
    if _flask_app is None:
        from app import create_app

        # The API container owns schema creation/migrations.
        _flask_app = create_app(init_db=False)
    return _flask_app


@celery.task(name="tasks.process_photo_background")
def process_photo_background(photo_id, user_id=None):
    """Run DeepFace detection + recognition for one photo. (user_id kept for v0 compatibility.)"""
    from models.db import db
    from services.processing_service import process_photo

    with _app().app_context():
        try:
            return process_photo(photo_id)
        finally:
            db.session.remove()
