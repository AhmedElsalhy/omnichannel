import click
from flask import Flask, abort, jsonify, request
from src.helpers.config import get_settings
from src.extensions import db, login_manager, migrate
from src.models import User, Customer, Conversation, Message

def create_app():
    # Load application settings
    settings = get_settings()

    # Initialize Flask
    app = Flask(__name__)

    # Load configuration
    app.config.update(
        SECRET_KEY=settings.SECRET_KEY,
        SQLALCHEMY_DATABASE_URI=settings.DATABASE_URL,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=settings.SESSION_COOKIE_SECURE,
    )

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        from src.models.user_model import UserModel

        return UserModel.get_by_id(int(user_id))

    @app.before_request
    def block_direct_uploads():
        # Uploaded customer media is served only through /media (login
        # required), never as public static files.
        if request.path.startswith("/static/uploads/"):
            abort(404)

    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "error": "Not Found",
            "message": "The requested resource does not exist."
        }), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        app.logger.exception("Internal server error")

        return jsonify({
            "error": "Internal Server Error",
            "message": "Something went wrong."
        }), 500

    # Register blueprints
    from src.routes.auth import auth_bp
    from src.routes.main import main_bp
    from src.routes.chat import chat_bp
    from src.routes.messenger_chat import messenger_chat_bp
    from src.routes.whatsapp_chat import whatsapp_chat_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(messenger_chat_bp)
    app.register_blueprint(whatsapp_chat_bp)

    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_admin(username, email, password):
        """Create the first inbox user."""
        from src.models.user_model import UserModel

        if UserModel.get_by_username(username) or UserModel.get_by_email(email):
            raise click.ClickException("A user with that username or email already exists.")
        UserModel.create(username=username, email=email, password=password)
        db.session.commit()
        click.echo(f"Created user {username!r}. Sign in at /login.")

    return app
