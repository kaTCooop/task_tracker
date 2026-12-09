"""Подключение к БД и зависимости FastAPI."""

import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from models import Base

# По умолчанию — SQLite, чтобы проект запускался одной командой.
# Для PostgreSQL задайте DB_URL, например:
# postgresql+psycopg2://postgres:postgres@localhost:5432/task_tracker
DB_URL = os.getenv("DB_URL", "sqlite:///./task_tracker.db")

IS_SQLITE = DB_URL.startswith("sqlite")

engine = create_engine(
    DB_URL,
    connect_args={"check_same_thread": False} if IS_SQLITE else {},
)

if IS_SQLITE:
    # SQLite не проверяет внешние ключи по умолчанию — включаем вручную.
    # В PostgreSQL FK работают из коробки, там это не нужно.
    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_conn, _record):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db():
    """Одна сессия на запрос (как в reference-проекте)."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Создаёт таблицы при старте.

    Для pet-проекта достаточно create_all; в реальном проекте
    схему меняют миграциями Alembic.
    """
    Base.metadata.create_all(engine)