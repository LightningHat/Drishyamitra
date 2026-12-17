from datetime import datetime

from sqlalchemy import func, or_

from models.db import db
from models.face import Face
from models.person import Person
from models.photo import Photo


def resolve_people(user_id, names):
    """Map names to this user's Person rows (case-insensitive, exact first then partial)."""
    people, missing = [], []
    for name in names or []:
        n = name.strip()
        if not n:
            continue
        person = Person.query.filter(Person.user_id == user_id, func.lower(Person.name) == n.lower()).first()
        if not person:
            person = (
                Person.query.filter(Person.user_id == user_id, Person.name.ilike(f"%{n}%"))
                .order_by(func.length(Person.name))
                .first()
            )
        if person and person not in people:
            people.append(person)
        elif not person:
            missing.append(n)
    return people, missing


def search_photos(user_id, person_ids=None, year=None, keyword=None, status=None, unlabeled=False, limit=None):
    """Photos of a user that contain *all* the given people, optionally filtered by year / keyword."""
    q = Photo.query.filter(Photo.user_id == user_id)
    for pid in person_ids or []:
        q = q.filter(Photo.id.in_(db.session.query(Face.photo_id).filter(Face.person_id == pid)))
    if unlabeled:
        q = q.filter(Photo.id.in_(db.session.query(Face.photo_id).filter(Face.person_id.is_(None))))
    if year:
        start, end = datetime(int(year), 1, 1), datetime(int(year) + 1, 1, 1)
        date_col = func.coalesce(Photo.taken_at, Photo.upload_date)
        q = q.filter(date_col >= start, date_col < end)
    if keyword:
        like = f"%{keyword.strip()}%"
        q = q.filter(or_(Photo.tags.ilike(like), Photo.original_name.ilike(like)))
    if status:
        q = q.filter(Photo.status == status)
    q = q.order_by(func.coalesce(Photo.taken_at, Photo.upload_date).desc(), Photo.id.desc())
    if limit:
        q = q.limit(limit)
    return q.all()
