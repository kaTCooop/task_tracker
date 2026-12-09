"""Task Tracker API — упрощённый прототип.

Домен: пользователь -> доски -> задачи (со статусом и дедлайном).

Запуск (из папки app/):
    uvicorn main:app --reload
Swagger: http://localhost:8000/docs
"""

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from database import get_db, init_db
from models import (
    Board,
    BoardCreate,
    BoardOut,
    Task,
    TaskCreate,
    TaskOut,
    TaskStatus,
    TaskUpdate,
    Token,
    User,
    UserCreate,
    UserOut,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Task Tracker API", version="0.1.0", lifespan=lifespan)


# --------------------------------------------------------------------- auth


@app.post("/auth/register", response_model=UserOut, status_code=201, tags=["auth"])
def register(user: UserCreate, db: Session = Depends(get_db)):
    email = user.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    db_user = User(
        email=email,
        full_name=user.full_name,
        password=hash_password(user.password),
        is_admin=False,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@app.post("/auth/token", response_model=Token, tags=["auth"])
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    email = form_data.username.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user.email))


@app.get("/auth/me", response_model=UserOut, tags=["auth"])
def me(user: User = Depends(get_current_user)):
    return user


# ------------------------------------------------------------------- boards


def _get_own_board(board_id: int, user: User, db: Session) -> Board:
    """Доска или 404. Чужие доски тоже дают 404, чтобы не раскрывать их наличие."""
    board = db.get(Board, board_id)
    if board is None or board.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Board not found")
    return board


@app.get("/boards", response_model=list[BoardOut], tags=["boards"])
def list_boards(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Board).filter(Board.owner_id == user.id).order_by(Board.id).all()


@app.post("/boards", response_model=BoardOut, status_code=201, tags=["boards"])
def create_board(board: BoardCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db_board = Board(title=board.title, owner_id=user.id)
    db.add(db_board)
    db.commit()
    db.refresh(db_board)
    return db_board


@app.get("/boards/{board_id}", response_model=BoardOut, tags=["boards"])
def get_board(board_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _get_own_board(board_id, user, db)


@app.delete("/boards/{board_id}", status_code=204, tags=["boards"])
def delete_board(board_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    board = _get_own_board(board_id, user, db)
    # Задачи удаляет каскад на уровне БД (ForeignKey ondelete=CASCADE)
    db.delete(board)
    db.commit()


# -------------------------------------------------------------------- tasks


@app.get("/boards/{board_id}/tasks", response_model=list[TaskOut], tags=["tasks"])
def list_tasks(
    board_id: int,
    status: Optional[TaskStatus] = Query(default=None, description="Фильтр по статусу"),
    assignee_id: Optional[int] = Query(default=None, description="Фильтр по исполнителю"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_own_board(board_id, user, db)
    query = db.query(Task).filter(Task.board_id == board_id)
    if status is not None:
        query = query.filter(Task.status == status)
    if assignee_id is not None:
        query = query.filter(Task.assignee_id == assignee_id)
    return query.order_by(Task.id).all()


@app.post("/boards/{board_id}/tasks", response_model=TaskOut, status_code=201, tags=["tasks"])
def create_task(
    board_id: int,
    task: TaskCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_own_board(board_id, user, db)
    db_task = Task(board_id=board_id, **task.model_dump())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@app.get("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"])
def get_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    _get_own_board(task.board_id, user, db)
    return task


@app.patch("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"])
def update_task(
    task_id: int,
    patch: TaskUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    _get_own_board(task.board_id, user, db)

    # exclude_unset: меняем только переданные поля, а не затираем остальные None
    for field, value in patch.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@app.delete("/tasks/{task_id}", status_code=204, tags=["tasks"])
def delete_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    _get_own_board(task.board_id, user, db)
    db.delete(task)
    db.commit()


@app.get("/", tags=["service"])
def root():
    return {"service": "Task Tracker API", "docs": "/docs"}