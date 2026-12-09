"""Тесты задач: CRUD, фильтры, изоляция и каскадное удаление."""


def _make_board(client, auth, title="Доска"):
    return client.post("/boards", json={"title": title}, headers=auth).json()["id"]


def test_create_task_defaults(client, auth):
    board_id = _make_board(client, auth)
    r = client.post(f"/boards/{board_id}/tasks", json={"title": "Задача"}, headers=auth)
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "todo"  # статус по умолчанию
    assert body["assignee_id"] is None
    assert body["deadline"] is None


def test_create_task_in_foreign_board(client, auth, second_auth):
    """Нельзя создать задачу в чужой доске."""
    board_id = _make_board(client, auth)
    r = client.post(f"/boards/{board_id}/tasks", json={"title": "Вторжение"}, headers=second_auth)
    assert r.status_code == 404


def test_invalid_status_rejected(client, auth):
    board_id = _make_board(client, auth)
    r = client.post(
        f"/boards/{board_id}/tasks",
        json={"title": "Задача", "status": "not_a_status"},
        headers=auth,
    )
    assert r.status_code == 422


def test_update_only_sent_fields(client, auth):
    """PATCH не должен затирать поля, которые не присылали."""
    board_id = _make_board(client, auth)
    task_id = client.post(
        f"/boards/{board_id}/tasks",
        json={"title": "Задача", "description": "Важное описание"},
        headers=auth,
    ).json()["id"]

    r = client.patch(f"/tasks/{task_id}", json={"status": "in_progress"}, headers=auth)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "in_progress"
    assert body["description"] == "Важное описание"  # не затёрлось
    assert body["title"] == "Задача"  # не затёрлось


def test_filter_by_status(client, auth):
    board_id = _make_board(client, auth)
    client.post(f"/boards/{board_id}/tasks", json={"title": "A", "status": "todo"}, headers=auth)
    client.post(f"/boards/{board_id}/tasks", json={"title": "B", "status": "done"}, headers=auth)

    titles = [t["title"] for t in client.get(
        f"/boards/{board_id}/tasks", params={"status": "todo"}, headers=auth
    ).json()]
    assert titles == ["A"]


def test_filter_by_assignee(client, auth):
    board_id = _make_board(client, auth)
    client.post(f"/boards/{board_id}/tasks", json={"title": "A", "assignee_id": 1}, headers=auth)
    client.post(f"/boards/{board_id}/tasks", json={"title": "B"}, headers=auth)

    titles = [t["title"] for t in client.get(
        f"/boards/{board_id}/tasks", params={"assignee_id": 1}, headers=auth
    ).json()]
    assert titles == ["A"]


def test_foreign_task_hidden(client, auth, second_auth):
    board_id = _make_board(client, auth)
    task_id = client.post(
        f"/boards/{board_id}/tasks", json={"title": "Секрет"}, headers=auth
    ).json()["id"]
    assert client.get(f"/tasks/{task_id}", headers=second_auth).status_code == 404
    assert client.patch(
        f"/tasks/{task_id}", json={"status": "done"}, headers=second_auth
    ).status_code == 404


def test_delete_board_cascades_tasks(client, auth):
    """Идея №1: FK ondelete=CASCADE — задачи удаляются вместе с доской."""
    board_id = _make_board(client, auth)
    task_id = client.post(
        f"/boards/{board_id}/tasks", json={"title": "Задача"}, headers=auth
    ).json()["id"]

    assert client.delete(f"/boards/{board_id}", headers=auth).status_code == 204
    assert client.get(f"/tasks/{task_id}", headers=auth).status_code == 404
