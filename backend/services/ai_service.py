"""DeepFace pipeline: detection (RetinaFace) -> alignment -> Facenet512 embeddings.

DeepFace / TensorFlow are imported lazily so the web API can start (and be tested)
without loading several hundred MB of models until a photo actually needs processing.
"""
import logging
import threading

import numpy as np
from flask import current_app, has_app_context

logger = logging.getLogger(__name__)

_lock = threading.Lock()  # TensorFlow models are not safe to build concurrently


def _cfg(key, default):
    if has_app_context():
        return current_app.config.get(key, default)
    return default


def _to_python(value):
    """Convert numpy scalars/arrays (as returned by DeepFace) into plain JSON-safe types."""
    if isinstance(value, dict):
        return {k: _to_python(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_python(v) for v in value]
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    return value


def _analyze_crop(DeepFace, img, area):
    """Age / gender / emotion for one already-detected face (keeps attributes aligned with embeddings)."""
    x, y, w, h = (int(area.get(k, 0)) for k in ("x", "y", "w", "h"))
    crop = img[max(y, 0):y + h, max(x, 0):x + w]
    if crop.size == 0:
        return {}
    result = DeepFace.analyze(
        img_path=crop,
        actions=["age", "gender", "emotion"],
        detector_backend="skip",
        enforce_detection=False,
        silent=True,
    )
    if isinstance(result, list):
        result = result[0] if result else {}
    return {
        "age": int(result.get("age")) if result.get("age") is not None else None,
        "gender": result.get("dominant_gender"),
        "emotion": result.get("dominant_emotion"),
    }


def process_image_pipeline(image_path):
    """Detect every face in the image and return its embedding, location and attributes.

    Returns a list of dicts: {embedding, facial_area, confidence, age, gender, emotion}.
    Returns [] when no face is found. Raises on unreadable images / model errors.
    """
    from deepface import DeepFace  # heavy import, deferred on purpose
    import cv2

    model_name = _cfg("FACE_MODEL", "Facenet512")
    detector = _cfg("FACE_DETECTOR", "retinaface")
    min_conf = _cfg("FACE_MIN_CONFIDENCE", 0.90)
    analyze = _cfg("ANALYZE_ATTRIBUTES", True)

    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read image: {image_path}")

    logger.info("AI pipeline started for %s", image_path)
    with _lock:
        reps = DeepFace.represent(
            img_path=img,
            model_name=model_name,
            detector_backend=detector,
            enforce_detection=False,
            align=True,
        )

        faces = []
        for rep in reps:
            confidence = float(rep.get("face_confidence") or 0)
            # With enforce_detection=False DeepFace returns the whole image (confidence 0)
            # when it finds nothing; skip those and other weak detections.
            if confidence < min_conf:
                continue
            area = _to_python(rep.get("facial_area", {}))
            face = {
                "embedding": _to_python(rep["embedding"]),
                "facial_area": {k: area.get(k) for k in ("x", "y", "w", "h")},
                "confidence": confidence,
                "age": None,
                "gender": None,
                "emotion": None,
            }
            if analyze:
                try:
                    face.update(_analyze_crop(DeepFace, img, area))
                except Exception as exc:  # attributes are a nice-to-have
                    logger.warning("Attribute analysis failed: %s", exc)
            faces.append(face)

    logger.info("AI pipeline found %d face(s) in %s", len(faces), image_path)
    return faces


def calculate_similarity(embedding1, embedding2):
    """Cosine similarity between two embeddings (1.0 = identical)."""
    a = np.asarray(embedding1, dtype=float)
    b = np.asarray(embedding2, dtype=float)
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)
