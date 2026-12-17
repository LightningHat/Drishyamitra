import io
import os
import sys

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Deterministic fake "identities": the red channel of a test image selects the person.
IDENTITIES = {
    10: np.eye(512)[0],   # alice
    20: np.eye(512)[1],   # bob
    30: np.eye(512)[2],   # carol
}


def fake_pipeline(path):
    """Stand-in for DeepFace: 1 face per image, embedding chosen by the image colour; red=0 -> no face."""
    with Image.open(path) as img:
        red = img.convert("RGB").getpixel((0, 0))[0]
    if red == 0:
        return []
    base = IDENTITIES[red] + np.random.default_rng(red).normal(0, 0.02, 512)
    return [{
        "embedding": base.tolist(),
        "facial_area": {"x": 10, "y": 12, "w": 40, "h": 44},
        "confidence": 0.99,
        "age": 30,
        "gender": "Woman",
        "emotion": "happy",
    }]


def make_image(red=10, fmt="PNG"):
    buf = io.BytesIO()
    Image.new("RGB", (120, 100), (red, 100, 100)).save(buf, format=fmt)
    buf.seek(0)
    return buf


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GMAIL_EMAIL", raising=False)
    import services.processing_service as ps

    monkeypatch.setattr(ps, "process_image_pipeline", fake_pipeline)

    from app import create_app

    application = create_app(
        TESTING=True,
        PROCESS_SYNC=True,
        USE_CELERY=False,
        GROQ_API_KEY=None,
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{tmp_path / 'test.db'}",
        UPLOAD_FOLDER=str(tmp_path / "uploads"),
    )
    yield application
    from models import db

    with application.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


def register_and_login(client, username="sumit", password="secret123"):
    client.post("/api/auth/register", json={"username": username, "email": f"{username}@example.com", "password": password})
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    return res.get_json()


@pytest.fixture
def auth(client):
    data = register_and_login(client)
    return {"Authorization": f"Bearer {data['access_token']}"}


def upload(client, auth, *reds, tags=None):
    files = [(make_image(r), f"img_{r}_{i}.png") for i, r in enumerate(reds)]
    data = {"files": files}
    if tags:
        data["tags"] = tags
    return client.post("/api/photos/upload", headers=auth, data=data, content_type="multipart/form-data")
