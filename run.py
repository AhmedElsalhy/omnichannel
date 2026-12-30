from src.helpers.config import get_settings
from src.main import create_app

app = create_app()


if __name__ == "__main__":
    settings = get_settings()
    app.run(
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        debug=settings.FLASK_DEBUG,
    )
