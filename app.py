from sqlite3 import SQLITE_CONSTRAINT_UNIQUE

from flask import Flask, redirect, render_template, request, url_for
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import create_database_engine
from models import Notes
from auth import configure_auth, login_required

TOPICS = (
    "Первое приложение Flask", "HTML, CSS и таблицы", "Маршрутизация и Jinja2", "База данных и миграции",
    "Авторизация", "Тема 6", "Тема 7", "Тема 8",
)

PROGRESS_ROWS = (
    ("Выполнение темы", ("100 %", "100 %", "100 %", "100 %", "100 %")),
    ("Выполнение ДЗ", ("100 %", "100 %", "100 %", "100 %", "100 %")),
    ("Комментарий", (
        "Главная страница Flask готова.",
        "Шаблон, стили и таблица готовы.",
        "Есть маршрут дневника и наследование шаблонов.",
        "Записи хранятся в SQLite. Добавлена миграция подзаголовка.",
        "Добавлены регистрация, вход и проверка срока токена.",
    )),
)


def create_app(database_path=None):
    app = Flask(__name__)
    engine = create_database_engine(database_path)
    app.extensions["diary_engine"] = engine
    configure_auth(app, engine)

    @app.get("/")
    @login_required
    def index():
        return render_template("index.html", topics=TOPICS, progress_rows=PROGRESS_ROWS)

    @app.route("/notes", methods=["GET", "POST"])
    @login_required
    def diary():
        title = subtitle = text = ""
        error = None
        status = 200
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            subtitle = request.form.get("subtitle", "").strip()
            text = request.form.get("text", "").strip()
            if not title or not text:
                error, status = "Заполните заголовок и текст записи.", 400
            elif len(title) > 120 or len(subtitle) > 180 or len(text) > 4000:
                error = "Допустимо до 120 символов в заголовке, 180 в подзаголовке и 4000 в тексте."
                status = 400
            else:
                try:
                    with Session(engine) as session, session.begin():
                        session.add(Notes(title=title, subtitle=subtitle or None, text=text))
                except IntegrityError as failure:
                    if getattr(failure.orig, "sqlite_errorcode", None) != SQLITE_CONSTRAINT_UNIQUE:
                        raise
                    error, status = "Запись с таким заголовком уже есть.", 409
                else:
                    return redirect(url_for("diary"), code=303)

        with Session(engine) as session:
            entries = list(session.scalars(select(Notes).order_by(Notes.id.desc())))
        return render_template(
            "notes.html", entries=entries, title=title, subtitle=subtitle, text=text, error=error,
        ), status

    return app


app = create_app()
