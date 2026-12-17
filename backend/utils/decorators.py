from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request


def current_user_id():
    """JWT identity is stored as a string; the database uses integers."""
    return int(get_jwt_identity())


def role_required(required_role):
    """Restrict a view to a role (admins always pass). Usage: @role_required('photographer')"""

    def wrapper(fn):
        @wraps(fn)
        def decorator(*args, **kwargs):
            verify_jwt_in_request()
            role = get_jwt().get("role")
            if role in (required_role, "admin"):
                return fn(*args, **kwargs)
            return jsonify({"error": f"Access forbidden: {required_role} role required"}), 403

        return decorator

    return wrapper
