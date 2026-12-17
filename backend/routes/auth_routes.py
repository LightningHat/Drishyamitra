import re

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required
from sqlalchemy import func

from models.db import db
from models.user import User
from utils.decorators import current_user_id

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SELF_ASSIGNABLE_ROLES = {"user", "photographer"}


def _tokens_for(user):
    claims = {"role": user.role}
    return {
        "access_token": create_access_token(identity=str(user.id), additional_claims=claims),
        "refresh_token": create_refresh_token(identity=str(user.id), additional_claims=claims),
        "user": user.to_dict(),
    }


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not username or not email or not password:
        return jsonify({"error": "Username, email and password are required"}), 400
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", username):
        return jsonify({"error": "Username must be 3-50 letters, digits, '.', '-' or '_'"}), 400
    if not EMAIL_RE.match(email):
        return jsonify({"error": "Invalid email address"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    if User.query.filter(func.lower(User.username) == username.lower()).first():
        return jsonify({"error": "Username already exists"}), 409
    if User.query.filter(func.lower(User.email) == email).first():
        return jsonify({"error": "Email already registered"}), 409

    # Admin cannot be self-assigned at sign-up.
    role = data.get("role", "user")
    if role not in SELF_ASSIGNABLE_ROLES:
        role = "user"

    user = User(username=username, email=email, role=role)
    user.set_password(password)
    try:
        db.session.add(user)
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        return jsonify({"error": f"Could not create account: {exc}"}), 500
    return jsonify({"message": "Account created successfully", "user": user.to_dict()}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    identifier = (data.get("username") or "").strip()
    if not identifier or not data.get("password"):
        return jsonify({"error": "Username and password are required"}), 400

    # Accept either username or email.
    user = User.query.filter(
        (func.lower(User.username) == identifier.lower()) | (func.lower(User.email) == identifier.lower())
    ).first()
    if user and user.check_password(data.get("password")):
        return jsonify(_tokens_for(user)), 200
    return jsonify({"error": "Invalid username or password"}), 401


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    user = db.session.get(User, current_user_id())
    if not user:
        return jsonify({"error": "User no longer exists"}), 401
    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return jsonify(access_token=token), 200


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    user = db.session.get(User, current_user_id())
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify(user.to_dict()), 200
