import os
from pathlib import Path

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def create_database_engine(path=None):
    default = Path(__file__).with_name("instance") / "diary.sqlite3"
    filename = Path(path or os.environ.get("DIARY_DB_PATH") or default).expanduser().resolve()
    filename.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(URL.create("sqlite+pysqlite", database=str(filename)))
