"""Тесты авторизации: регистрация, логин, защита эндпоинтов."""


def test_register_success(client):
    r = client.post(
        "/auth/register",
        json={"email": "new@test.ru", "full_name": "Новый", "password": "secret123"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "new@test.ru"
    assert "password" not in body  # пароль никогда не отдаём наружу


def test_register_duplicate_email(client):
    payload = {"email": "dup@test.ru", "full_name": "Дубль", "password": "secret123"}
    assert client.post("/auth/register", json=payload).status_code == 201
    assert client.post("/auth/register", json=payload).status_code == 400


def test_register_short_password(client):
    r = client.post(
        "/auth/register",
        json={"email": "x@test.ru", "full_name": "X", "password": "123"},
    )
    assert r.status_code == 422  # валидация Pydantic


def test_login_success(client):
    client.post(
        "/auth/register",
        json={"email": "login@test.ru", "full_name": "Логин", "password": "secret123"},
    )
    r = client.post(
        "/auth/token", data={"username": "login@test.ru", "password": "secret123"}
    )
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"


def test_login_wrong_password(client):
    client.post(
        "/auth/register",
        json={"email": "login2@test.ru", "full_name": "Логин", "password": "secret123"},
    )
    r = client.post("/auth/token", data={"username": "login2@test.ru", "password": "wrong"})
    assert r.status_code == 401


def test_endpoint_requires_token(client):
    assert client.get("/boards").status_code == 401


def test_invalid_token_rejected(client):
    assert client.get("/boards", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401


def test_me(client, auth):
    r = client.get("/auth/me", headers=auth)
    assert r.status_code == 200
    assert r.json()["email"] == "user@test.ru"
