from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from src.models.user_model import UserModel

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        user = UserModel.get_by_username(username)

        if user and user.is_active and UserModel.check_password(user, password):
            login_user(user)
            next_page = request.args.get("next") or ""
            # Only allow local redirect targets.
            if not next_page.startswith("/") or next_page.startswith("//"):
                next_page = url_for("main.home")
            return redirect(next_page)

        flash("Invalid username or password.", "error")

    return render_template("login.html")


@auth_bp.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))
