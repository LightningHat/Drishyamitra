from conftest import register_and_login, upload


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.get_json()["database"] == "ok"


def test_register_login_refresh_me(client):
    res = client.post("/api/auth/register", json={"username": "abc", "email": "abc@x.com", "password": "pw"})
    assert res.status_code == 400  # password too short
    res = client.post("/api/auth/register", json={"username": "abc", "email": "abc@x.com", "password": "secret1", "role": "admin"})
    assert res.status_code == 201
    assert res.get_json()["user"]["role"] == "user"  # cannot self-assign admin
    assert client.post("/api/auth/register", json={"username": "ABC", "email": "z@x.com", "password": "secret1"}).status_code == 409

    assert client.post("/api/auth/login", json={"username": "abc", "password": "wrong"}).status_code == 401
    tokens = client.post("/api/auth/login", json={"username": "abc@x.com", "password": "secret1"}).get_json()
    assert tokens["user"]["username"] == "abc"

    res = client.post("/api/auth/refresh", headers={"Authorization": f"Bearer {tokens['refresh_token']}"})
    assert res.status_code == 200
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {res.get_json()['access_token']}"})
    assert me.get_json()["email"] == "abc@x.com"


def test_requires_auth(client):
    res = client.get("/api/photos")
    assert res.status_code == 401
    assert res.get_json()["code"] == "token_missing"


def test_upload_process_label_and_autolabel(client, auth):
    res = upload(client, auth, 10, 10, 20, 0)
    assert res.status_code == 202, res.get_json()
    assert len(res.get_json()["photos"]) == 4

    photos = client.get("/api/photos", headers=auth).get_json()
    assert all(p["status"] == "done" for p in photos)
    assert sorted(p["face_count"] for p in photos) == [0, 1, 1, 1]

    # Label one of alice's faces; the other alice photo should be auto-labeled.
    alice_face = next(p for p in photos if p["original_name"].startswith("img_10"))["faces"][0]
    res = client.post(f"/api/faces/{alice_face['id']}/label", headers=auth, json={"name": "Alice"})
    assert res.status_code == 200
    assert res.get_json()["auto_labeled"] == 1

    people = client.get("/api/people", headers=auth).get_json()
    assert [(p["name"], p["photo_count"]) for p in people] == [("Alice", 2)]

    # New uploads of alice are recognized automatically.
    upload(client, auth, 10)
    alice = client.get(f"/api/people/{people[0]['id']}", headers=auth).get_json()
    assert len(alice["photos"]) == 3

    # Filter by name
    assert len(client.get("/api/photos?name=alice", headers=auth).get_json()) == 3
    assert client.get("/api/photos?name=nobody", headers=auth).get_json() == []

    stats = client.get("/api/photos/stats", headers=auth).get_json()
    assert stats["photos"] == 5 and stats["people"] == 1 and stats["unlabeled_faces"] == 1


def test_file_served_with_query_token_and_isolated_between_users(client, auth):
    photo_id = upload(client, auth, 10).get_json()["photo_id"]
    token = auth["Authorization"].split()[1]
    res = client.get(f"/api/photos/{photo_id}/file?jwt={token}")
    assert res.status_code == 200 and res.mimetype == "image/png"

    other = register_and_login(client, "eve")
    eve = {"Authorization": f"Bearer {other['access_token']}"}
    assert client.get(f"/api/photos/{photo_id}", headers=eve).status_code == 404
    assert client.get(f"/api/photos/{photo_id}/file", headers=eve).status_code == 404
    assert client.get("/api/photos", headers=eve).get_json() == []


def test_reject_non_images(client, auth):
    import io

    res = client.post(
        "/api/photos/upload",
        headers=auth,
        data={"file": (io.BytesIO(b"not an image"), "evil.jpg")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 400
    res = client.post(
        "/api/photos/upload",
        headers=auth,
        data={"file": (io.BytesIO(b"x"), "script.exe")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 400


def test_rename_merge_delete_person(client, auth):
    upload(client, auth, 10, 20)
    photos = client.get("/api/photos", headers=auth).get_json()
    f1, f2 = photos[0]["faces"][0], photos[1]["faces"][0]
    p1 = client.post(f"/api/faces/{f1['id']}/label", headers=auth, json={"name": "X"}).get_json()["person"]
    p2 = client.post(f"/api/faces/{f2['id']}/label", headers=auth, json={"name": "Y"}).get_json()["person"]

    res = client.patch(f"/api/people/{p1['id']}", headers=auth, json={"email": "x@example.com", "phone": "+91 98765 43210"})
    assert res.get_json()["person"]["phone"] == "+919876543210"
    res = client.patch(f"/api/people/{p2['id']}", headers=auth, json={"name": "x"})
    assert res.get_json()["merged"] is True
    people = client.get("/api/people", headers=auth).get_json()
    assert len(people) == 1 and people[0]["face_count"] == 2

    assert client.delete(f"/api/people/{people[0]['id']}", headers=auth).status_code == 200
    assert client.get("/api/people", headers=auth).get_json() == []
    assert client.get("/api/photos/stats", headers=auth).get_json()["unlabeled_faces"] == 2


def test_face_thumbnail_and_delete_photo(client, auth):
    pid = upload(client, auth, 10).get_json()["photo_id"]
    face = client.get(f"/api/photos/{pid}", headers=auth).get_json()["faces"][0]
    res = client.get(f"/api/faces/{face['id']}/thumbnail", headers=auth)
    assert res.status_code == 200 and res.mimetype == "image/jpeg"
    assert client.delete(f"/api/photos/{pid}", headers=auth).status_code == 200
    assert client.get(f"/api/photos/{pid}", headers=auth).status_code == 404


def test_chat_rules_search_share_and_people(client, auth):
    upload(client, auth, 10, 20, tags="Diwali party")
    photos = client.get("/api/photos", headers=auth).get_json()
    for p in photos:
        name = "Priya" if p["original_name"].startswith("img_10") else "Rohan"
        client.post(f"/api/faces/{p['faces'][0]['id']}/label", headers=auth, json={"name": name})

    res = client.post("/api/chat/ask", headers=auth, json={"query": "Show me photos of Priya"}).get_json()
    assert len(res["photos"]) == 1 and "Priya" in res["answer"]

    res = client.post("/api/chat/ask", headers=auth, json={"query": "Who is in my photos?"}).get_json()
    assert res["intent"]["action"] == "list_people" and "Rohan" in res["answer"]

    res = client.post("/api/chat/ask", headers=auth, json={"query": "photos of Rohan from 1999"}).get_json()
    assert res["photos"] == []

    res = client.post("/api/chat/ask", headers=auth, json={"query": "Send Rohan's photos to rohan@example.com"}).get_json()
    assert res["pending_action"] == {"method": "email", "recipient": "rohan@example.com", "photo_ids": [res["photos"][0]["id"]]}

    res = client.post("/api/chat/ask", headers=auth, json={"query": "share photos of Priya on whatsapp 9876543210"}).get_json()
    assert res["pending_action"]["method"] == "whatsapp"
    assert res["pending_action"]["recipient"] == "9876543210"

    res = client.post("/api/chat/ask", headers=auth, json={"query": "Show photos of Gandalf"}).get_json()
    assert res["photos"] == []

    res = client.post("/api/chat/ask", headers=auth, json={"query": "hello"}).get_json()
    assert res["intent"]["action"] == "none" and res["answer"]


def test_delivery_email_not_configured_is_logged(client, auth):
    pid = upload(client, auth, 10).get_json()["photo_id"]
    res = client.post("/api/delivery/email", headers=auth, json={"photo_ids": [pid], "email": "a@b.com"})
    assert res.status_code == 502
    hist = client.get("/api/delivery/history", headers=auth).get_json()
    assert hist[0]["status"] == "Failed" and hist[0]["method"] == "Email"
    assert client.post("/api/delivery/email", headers=auth, json={"photo_ids": [pid], "email": "bad"}).status_code == 400
    assert client.post("/api/delivery/email", headers=auth, json={"photo_ids": [999], "email": "a@b.com"}).status_code == 404


def test_delivery_email_success(client, auth, monkeypatch):
    import routes.delivery_routes as dr

    sent = {}

    def fake_send(to, subject, body, paths):
        sent.update(to=to, n=len(paths))
        return True, "Success"

    monkeypatch.setattr(dr, "send_photo_email", fake_send)
    ids = [p["id"] for p in upload(client, auth, 10, 20).get_json()["photos"]]
    res = client.post("/api/delivery/email", headers=auth, json={"photo_ids": ids, "email": "a@b.com"})
    assert res.status_code == 200 and sent == {"to": "a@b.com", "n": 2}
    assert len(client.get("/api/delivery/history", headers=auth).get_json()) == 2

    # History survives photo deletion
    client.delete(f"/api/photos/{ids[0]}", headers=auth)
    hist = client.get("/api/delivery/history", headers=auth).get_json()
    assert len(hist) == 2 and any(h["photo_id"] is None for h in hist)


def test_delivery_whatsapp(client, auth, monkeypatch):
    import routes.delivery_routes as dr

    monkeypatch.setattr(dr, "whatsapp_status", lambda: {"ready": True, "state": "ready"})
    monkeypatch.setattr(dr, "send_whatsapp_with_retry", lambda phone, cap, path, filename=None: (True, "Success"))
    pid = upload(client, auth, 10).get_json()["photo_id"]
    res = client.post("/api/delivery/whatsapp", headers=auth, json={"photo_id": pid, "phone": "919876543210"})
    assert res.status_code == 200 and res.get_json()["sent"] == 1
    res = client.post("/api/delivery/whatsapp", headers=auth, json={"photo_id": pid, "phone": "123"})
    assert res.status_code == 400


def test_delivery_whatsapp_service_down_fails_fast(client, auth, monkeypatch):
    import routes.delivery_routes as dr

    monkeypatch.setenv("WHATSAPP_SERVICE_URL", "http://127.0.0.1:9")
    calls = []
    monkeypatch.setattr(dr, "send_whatsapp_with_retry", lambda *a, **k: calls.append(a) or (True, "Success"))
    ids = [p["id"] for p in upload(client, auth, 10, 20).get_json()["photos"]]
    res = client.post("/api/delivery/whatsapp", headers=auth, json={"photo_ids": ids, "phone": "919876543210"})
    assert res.status_code == 503 and "unreachable" in res.get_json()["error"]
    assert calls == []  # no per-photo attempts
    hist = client.get("/api/delivery/history", headers=auth).get_json()
    assert len(hist) == 2 and all(h["status"] == "Failed" for h in hist)


def test_whatsapp_service_unreachable_reports_error(monkeypatch, tmp_path):
    from services import whatsapp_service as ws

    monkeypatch.setenv("WHATSAPP_SERVICE_URL", "http://127.0.0.1:9")
    img = tmp_path / "a.jpg"
    img.write_bytes(b"x")
    ok, msg = ws.send_whatsapp_with_retry("9876543210", "hi", str(img), retries=0)
    assert not ok and "unreachable" in msg
    assert ws.normalize_phone("98765 43210") == "919876543210"
    ok, msg = ws.send_whatsapp_with_retry("123", "hi", str(img), retries=0)
    assert not ok and "Invalid phone" in msg


def test_failed_processing_sets_status(client, auth, monkeypatch):
    import services.processing_service as ps

    def boom(path):
        raise RuntimeError("model exploded")

    monkeypatch.setattr(ps, "process_image_pipeline", boom)
    pid = upload(client, auth, 10).get_json()["photo_id"]
    photo = client.get(f"/api/photos/{pid}", headers=auth).get_json()
    assert photo["status"] == "failed" and "model exploded" in photo["error"]

    import conftest

    monkeypatch.setattr(ps, "process_image_pipeline", conftest.fake_pipeline)
    assert client.post(f"/api/photos/{pid}/reprocess", headers=auth).status_code == 202
    assert client.get(f"/api/photos/{pid}", headers=auth).get_json()["status"] == "done"


def test_chat_unknown_name_falls_back_to_tag(client, auth):
    upload(client, auth, 10, tags="Diwali")
    upload(client, auth, 20)
    res = client.post("/api/chat/ask", headers=auth, json={"query": "Show photos of Diwali"}).get_json()
    assert len(res["photos"]) == 1
