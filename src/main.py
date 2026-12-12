from flask import Flask, jsonify
from src.helpers.config import get_settings
from src.extensions import db, migrate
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
    )

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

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
    from src.routes.main import main_bp
    from src.routes.chat import chat_bp
    from src.routes.messenger_chat import messenger_chat_bp
    from src.routes.whatsapp_chat import whatsapp_chat_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(messenger_chat_bp)
    app.register_blueprint(whatsapp_chat_bp)

    return app
