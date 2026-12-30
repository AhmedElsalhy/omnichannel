from pathlib import Path

from flask import Blueprint, abort, current_app, render_template, send_from_directory
from flask_login import login_required

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
@login_required
def home():
    return render_template("conversation.html")


@main_bp.get("/media/<path:filename>")
@login_required
def media(filename):
    """Serve uploaded customer media only to signed-in users."""
    uploads_dir = Path(current_app.static_folder) / "uploads"
    return send_from_directory(uploads_dir, filename)
