import logging

import numpy as np
from flask import current_app, has_app_context

from models.db import db
from models.face import Face
from models.person import Person
from models.photo import Photo

logger = logging.getLogger(__name__)


def _threshold(threshold):
    if threshold is not None:
        return threshold
    if has_app_context():
        return current_app.config.get("FACE_MATCH_THRESHOLD", 0.70)
    return 0.70


def _normalize(matrix):
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1
    return matrix / norms


def identify_face(new_embedding, user_id, threshold=None):
    """Match an embedding against this user's labeled faces.

    Returns (Person, score) for the best match above the threshold, else (None, best_score).
    """
    threshold = _threshold(threshold)
    known = (
        Face.query.join(Person, Face.person_id == Person.id)
        .filter(Person.user_id == int(user_id))
        .all()
    )
    if not known:
        return None, 0.0

    matrix = _normalize(np.asarray([f.embedding for f in known], dtype=float))
    query = np.asarray(new_embedding, dtype=float)
    norm = np.linalg.norm(query)
    if norm == 0:
        return None, 0.0
    scores = matrix @ (query / norm)
    best = int(np.argmax(scores))
    best_score = float(scores[best])

    if best_score >= threshold:
        person = known[best].identity
        logger.info("Match found: %s (score %.2f)", person.name, best_score)
        return person, best_score
    return None, best_score


def propagate_label(person, threshold=None):
    """After a face is labeled, auto-assign that person to similar unlabeled faces of the same user.

    Returns the number of faces newly assigned.
    """
    threshold = _threshold(threshold)
    references = [f.embedding for f in person.faces]
    if not references:
        return 0
    ref = _normalize(np.asarray(references, dtype=float))

    unlabeled = (
        Face.query.join(Photo, Face.photo_id == Photo.id)
        .filter(Photo.user_id == person.user_id, Face.person_id.is_(None))
        .all()
    )
    assigned = 0
    for face in unlabeled:
        vec = np.asarray(face.embedding, dtype=float)
        norm = np.linalg.norm(vec)
        if norm == 0:
            continue
        score = float(np.max(ref @ (vec / norm)))
        if score >= threshold:
            face.person_id = person.id
            face.match_score = score
            assigned += 1
    if assigned:
        db.session.commit()
        logger.info("Auto-labeled %d face(s) as %s", assigned, person.name)
    return assigned
