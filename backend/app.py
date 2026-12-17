import logging
import os

from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from sqlalchemy import inspect
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

from config import Config
from models import db  # noqa: F401  (imports every model so metadata is complete)

logger = logging.getLogger("drishyamitra")
migrate = Migrate()
jwt = JWTManager()


def init_database(app):
    """Create the schema on a fresh database, or apply pending migrations on an existing one."""
    from flask_migrate import stamp, upgrade

    migrations_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "migrations")
    tables = set(inspect(db.engine).get_table_names())
    if "users" not in tables:
        db.create_all()
        stamp(directory=migrations_dir)
        logger.info("Created database schema at %s", app.config["SQLALCHEMY_DATABASE_URI"].split("@")[-1])
    elif "alembic_version" in tables:
        upgrade(directory=migrations_dir)
    else:
        logger.warning("Database has tables but no migration history; run 'flask db stamp head' if needed.")


def register_jwt_handlers():
    @jwt.expired_token_loader
    def expired(_header, _payload):
        return jsonify({"error": "Token has expired", "code": "token_expired"}), 401

    @jwt.invalid_token_loader
    def invalid(reason):
        return jsonify({"error": f"Invalid token: {reason}", "code": "token_invalid"}), 401

    @jwt.unauthorized_loader
    def missing(reason):
        return jsonify({"error": f"Authorization required: {reason}", "code": "token_missing"}), 401


def create_app(config_object=Config, init_db=True, **overrides):
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.config.update(overrides)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite:///"):
        os.makedirs(os.path.dirname(app.config["SQLALCHEMY_DATABASE_URI"][len("sqlite:///"):]) or ".", exist_ok=True)

    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    db.init_app(app)
    migrate.init_app(app, db, directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), "migrations"))
    jwt.init_app(app)
    register_jwt_handlers()

    from routes.auth_routes import auth_bp
    from routes.chat_routes import chat_bp
    from routes.delivery_routes import delivery_bp
    from routes.face_routes import face_bp
    from routes.people_routes import people_bp
    from routes.photo_routes import photo_bp

    for bp in (auth_bp, photo_bp, face_bp, people_bp, chat_bp, delivery_bp):
        app.register_blueprint(bp)

    @app.route("/api/health")
    def health():
        from services.chatbot_service import is_llm_available
        from services.email_service import email_configured

        try:
            db.session.execute(db.text("SELECT 1"))
            database = "ok"
        except Exception as exc:  # pragma: no cover
            database = f"error: {exc}"
        return jsonify({
            "status": "active",
            "database": database,
            "background_jobs": "celery" if app.config["USE_CELERY"] else "thread",
            "chatbot": "groq" if is_llm_available() else "rules",
            "email": email_configured(),
        }), 200

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_e):
        mb = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
        return jsonify({"error": f"Upload too large (limit {mb}MB per request)"}), 413

    @app.errorhandler(HTTPException)
    def http_error(e):
        return jsonify({"error": e.description}), e.code

    @app.errorhandler(Exception)
    def unhandled(e):
        logger.exception("Unhandled error")
        db.session.rollback()
        return jsonify({"error": "Internal server error"}), 500

    if init_db:
        with app.app_context():
            init_database(app)

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "1") == "1",
        use_reloader=False,  # the reloader would start the photo-processing thread twice
    )
