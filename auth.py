import os
import re
import secrets
from functools import wraps
from sqlite3 import SQLITE_CONSTRAINT_UNIQUE

from flask import abort, g, redirect, render_template, request, session, url_for
from itsdangerous import BadData, URLSafeTimedSerializer
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from werkzeug.security import check_password_hash, generate_password_hash

from models import Users


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("login"), code=303)
        return view(*args, **kwargs)

    return wrapped


def configure_auth(app, engine):
    app.config.update(
        SECRET_KEY=os.environ.get("DIARY_SECRET_KEY") or secrets.token_hex(32),
        AUTH_TOKEN_MAX_AGE=1800,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("DIARY_HTTPS") == "1",
    )

    def serializer():
        return URLSafeTimedSerializer(app.secret_key, salt="diary-login")

    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return session["csrf_token"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def load_user():
        g.user = None
        token = session.get("auth_token")
        if token:
            try:
                data = serializer().loads(token, max_age=app.config["AUTH_TOKEN_MAX_AGE"])
            except BadData:
                session.clear()
            else:
                with Session(engine) as db:
                    g.user = db.get(Users, data["user_id"])
                if g.user is None:
                    session.clear()

        # Защищённые маршруты сами перенаправляют гостя на страницу входа.
        if request.method == "POST" and (g.user or request.endpoint in {"login", "register"}):
            expected = session.get("csrf_token")
            supplied = request.form.get("csrf_token", "").encode()
            if not expected or not secrets.compare_digest(expected.encode(), supplied):
                abort(400, description="Форма устарела. Обновите страницу и повторите отправку.")

    @app.get("/home")
    def home():
        return render_template("home.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user is not None:
            return redirect(url_for("index"))
        if request.method == "GET":
            return render_template("auth.html", register=True)

        username = request.form.get("username", "").strip().lower()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        error = None
        if not re.fullmatch(r"[a-z0-9_]{3,40}", username):
            error = "Логин должен содержать от 3 до 40 латинских букв, цифр или знаков подчёркивания."
        elif len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+", email):
            error = "Укажите корректный email."
        elif not 8 <= len(password) <= 128:
            error = "Пароль должен содержать от 8 до 128 символов."
        if error:
            return render_template("auth.html", register=True, error=error, username=username, email=email), 400

        try:
            with Session(engine) as db, db.begin():
                db.add(Users(username=username, email=email, password=generate_password_hash(password)))
        except IntegrityError as failure:
            if getattr(failure.orig, "sqlite_errorcode", None) != SQLITE_CONSTRAINT_UNIQUE:
                raise
            return render_template(
                "auth.html", register=True, username=username, email=email,
                error="Этот логин или email уже используется.",
            ), 409
        return redirect(url_for("login", registered=1), code=303)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user is not None:
            return redirect(url_for("index"))
        if request.method == "GET":
            return render_template("auth.html", register=False)

        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        user = None
        if 3 <= len(username) <= 40 and 8 <= len(password) <= 128:
            with Session(engine) as db:
                user = db.scalar(select(Users).where(Users.username == username))
        if user is None or not check_password_hash(user.password, password):
            return render_template(
                "auth.html", register=False, username=username, error="Неверный логин или пароль.",
            ), 401

        session.clear()
        session["auth_token"] = serializer().dumps({
            "user_id": user.id, "nonce": secrets.token_urlsafe(16),
        })
        return redirect(url_for("index"), code=303)

    @app.post("/logout")
    @login_required
    def logout():
        session.clear()
        return redirect(url_for("home"), code=303)
