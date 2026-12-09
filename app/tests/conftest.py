"""Общие фикстуры для тестов.

Каждый тестовый прогон использует свежую SQLite-БД во временном файле,
поэтому тесты не трогают рабочую базу и не зависят друг от друга.
"""

import os
import tempfile

import pytest

# Подменяем DB_URL ДО импорта приложения — иначе engine создастся на рабочей базе
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DB_URL"] = f"sqlite:///{_tmp_db.name}"

from fastapi.testclient import TestClient  # noqa: E402

from database import engine, init_db  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture()
def client():
    """Клиент с чистой базой на каждый тест."""
    from models import Base

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    init_db()
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(engine)


@pytest.fixture()
def auth(client):
    """Зарегистрированный пользователь + заголовок авторизации."""
    client.post(
        "/auth/register",
        json={"email": "user@test.ru", "full_name": "Тест", "password": "secret123"},
    )
    token = client.post(
        "/auth/token", data={"username": "user@test.ru", "password": "secret123"}
    ).json()
    return {"Authorization": f"Bearer {token['access_token']}"}


@pytest.fixture()
def second_auth(client):
    """Второй пользователь — для проверок изоляции данных."""
    client.post(
        "/auth/register",
        json={"email": "evil@test.ru", "full_name": "Злоумышленник", "password": "secret123"},
    )
    token = client.post(
        "/auth/token", data={"username": "evil@test.ru", "password": "secret123"}
    ).json()
    return {"Authorization": f"Bearer {token['access_token']}"}
