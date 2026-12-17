import os
import logging
import datetime

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATA_DIR = os.getenv("DATA_DIR", os.path.join(BASE_DIR, "data"))


def _bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


class Config:
    # --- Database ---
    # Absolute path so the app, migrations and the Celery worker all use the same file.
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///" + os.path.join(DATA_DIR, "drishyamitra.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # --- Security & JWT ---
    SECRET_KEY = os.getenv("SECRET_KEY", "drishyamitra-dev-key-change-me")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "drishyamitra-dev-jwt-key-change-me")
    JWT_ACCESS_TOKEN_EXPIRES = datetime.timedelta(hours=int(os.getenv("JWT_ACCESS_HOURS", "1")))
    JWT_REFRESH_TOKEN_EXPIRES = datetime.timedelta(days=30)
    # Headers for API calls; query string so <img src="...?jwt=..."> can load protected images.
    JWT_TOKEN_LOCATION = ["headers", "query_string"]
    JWT_QUERY_STRING_NAME = "jwt"

    # --- CORS ---
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")

    # --- Background processing ---
    # When false (default for local dev) photos are processed in a background thread
    # inside the Flask process, so Redis/Celery are not required.
    USE_CELERY = _bool("USE_CELERY", False)
    CELERY_BROKER_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    CELERY_RESULT_BACKEND = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # --- Storage ---
    DATA_DIR = DATA_DIR
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", os.path.join(DATA_DIR, "uploads"))
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "32")) * 1024 * 1024
    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "bmp"}

    # --- AI ---
    FACE_MODEL = os.getenv("FACE_MODEL", "Facenet512")
    FACE_DETECTOR = os.getenv("FACE_DETECTOR", "retinaface")
    # Cosine similarity needed to treat two faces as the same person.
    # DeepFace's own Facenet512 cutoff is cosine distance 0.30, i.e. similarity 0.70.
    FACE_MATCH_THRESHOLD = float(os.getenv("FACE_MATCH_THRESHOLD", "0.70"))
    # Detections below this confidence are discarded (removes "whole image" pseudo-faces).
    FACE_MIN_CONFIDENCE = float(os.getenv("FACE_MIN_CONFIDENCE", "0.90"))
    ANALYZE_ATTRIBUTES = _bool("ANALYZE_ATTRIBUTES", True)

    # --- External services ---
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    WHATSAPP_SERVICE_URL = os.getenv("WHATSAPP_SERVICE_URL", "http://localhost:3001")
