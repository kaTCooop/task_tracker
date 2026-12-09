# Task Tracker API

Упрощённый прототип трекера задач на **FastAPI + SQLAlchemy + PostgreSQL**.
Домен: пользователь → доски → задачи.

Сделан в стиле reference-проекта (`restful_async_app`): плоская структура,
импорты без пакетов, запуск из папки `app/`.

## Что умеет

- регистрация и вход по JWT (OAuth2 password flow);
- CRUD досок; каждый видит только свои доски;
- CRUD задач внутри доски;
- статусы задач: `todo` / `in_progress` / `done`;
- фильтры задач: `?status=...&assignee_id=...`;
- дедлайн, описание, исполнитель у задачи.

## Структура

```
task_tracker/
├── requirements.txt
├── .env.example
└── app/
    ├── main.py       # роуты
    ├── models.py     # ORM-модели + Pydantic-схемы
    ├── database.py   # движок, сессии, создание таблиц
    └── auth.py       # JWT, пароли, get_current_user
```

## Запуск

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# PostgreSQL (создать пустую БД заранее):
export DB_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/task_tracker"
export SECRET_KEY="любая-длинная-строка"

cd app
uvicorn main:app --reload
```

Без `DB_URL` приложение поднимется на SQLite-файле `app/task_tracker.db` —
удобно для быстрой проверки.

Swagger: http://localhost:8000/docs

## Пример сценария (curl)

```bash
# 1. регистрация
curl -X POST localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"demo@test.ru","full_name":"Демо","password":"secret123"}'

# 2. токен
curl -X POST localhost:8000/auth/token \
  -d 'username=demo@test.ru&password=secret123'
# -> {"access_token":"...","token_type":"bearer"}

TOKEN="вставьте access_token"

# 3. доска
curl -X POST localhost:8000/boards \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"title":"REST API v2"}'

# 4. задача
curl -X POST localhost:8000/boards/1/tasks \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"title":"Написать тесты","deadline":"2026-12-15"}'

# 5. переместить задачу в работу
curl -X PATCH localhost:8000/tasks/1 \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"status":"in_progress"}'
```

## Эндпоинты

| Метод | Путь | Описание |
|---|---|---|
| POST | `/auth/register` | регистрация |
| POST | `/auth/token` | получить JWT |
| GET | `/auth/me` | текущий пользователь |
| GET | `/boards` | мои доски |
| POST | `/boards` | создать доску |
| GET | `/boards/{id}` | доска по id |
| DELETE | `/boards/{id}` | удалить доску с задачами |
| GET | `/boards/{id}/tasks` | задачи (фильтры `status`, `assignee_id`) |
| POST | `/boards/{id}/tasks` | создать задачу |
| GET | `/tasks/{id}` | задача по id |
| PATCH | `/tasks/{id}` | частично обновить задачу |
| DELETE | `/tasks/{id}` | удалить задачу |

## Чем отличается от reference

- есть проверка владельца: чужие доски отдают **404**, а не 403 (не раскрываем существование);
- пароли — через `bcrypt` напрямую (в reference был `passlib`, который требует отдельной зависимости);
- секреты берутся из окружения, а не захардкожены в коде;
- PATCH-обновление задачи меняет только присланные поля (`exclude_unset`).

## Что добавить дальше (для портфолио)

1. Alembic вместо `create_all` — миграции схемы.
2. Роли на доске (`owner`/`editor`/`viewer`) через таблицу `board_members`.
3. Пагинацию и сортировку задач.
4. pytest + `httpx.AsyncClient` и тестовую БД.
5. Docker Compose с PostgreSQL.
6. Асинхронный стек: `asyncpg` + `AsyncSession` (сейчас код синхронный).
