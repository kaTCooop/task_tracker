"""Тесты досок: CRUD и изоляция пользователей."""


def test_create_board(client, auth):
    r = client.post("/boards", json={"title": "Моя доска"}, headers=auth)
    assert r.status_code == 201
    assert r.json() == {"id": 1, "title": "Моя доска", "owner_id": 1}


def test_list_only_own_boards(client, auth, second_auth):
    client.post("/boards", json={"title": "Доска первого"}, headers=auth)
    client.post("/boards", json={"title": "Доска второго"}, headers=second_auth)

    titles_1 = [b["title"] for b in client.get("/boards", headers=auth).json()]
    titles_2 = [b["title"] for b in client.get("/boards", headers=second_auth).json()]
    assert titles_1 == ["Доска первого"]
    assert titles_2 == ["Доска второго"]


def test_foreign_board_hidden(client, auth, second_auth):
    """Чужая доска = 404, а не 403 (не раскрываем существование)."""
    board_id = client.post("/boards", json={"title": "Секрет"}, headers=auth).json()["id"]
    assert client.get(f"/boards/{board_id}", headers=second_auth).status_code == 404


def test_cannot_delete_foreign_board(client, auth, second_auth):
    board_id = client.post("/boards", json={"title": "Секрет"}, headers=auth).json()["id"]
    assert client.delete(f"/boards/{board_id}", headers=second_auth).status_code == 404
    # доска на месте
    assert client.get(f"/boards/{board_id}", headers=auth).status_code == 200


def test_delete_board(client, auth):
    board_id = client.post("/boards", json={"title": "Удалить"}, headers=auth).json()["id"]
    assert client.delete(f"/boards/{board_id}", headers=auth).status_code == 204
    assert client.get(f"/boards/{board_id}", headers=auth).status_code == 404


def test_get_missing_board(client, auth):
    assert client.get("/boards/999", headers=auth).status_code == 404
