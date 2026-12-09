"""Модели БД (SQLAlchemy) и схемы API (Pydantic).

Как и в reference-проекте, ORM-модели и Pydantic-схемы живут в одном файле:
для небольшого pet-проекта это удобно и не мешает читать код.
"""

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field
from sqlalchemy import Boolean, Date, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------- ORM-модели


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(100))
    password: Mapped[str] = mapped_column(String(100))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)


class Board(Base):
    __tablename__ = "boards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    # FK с каскадом: при удалении пользователя его доски удаляются сами
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # FK с каскадом: при удалении доски её задачи удаляются сами
    board_id: Mapped[int] = mapped_column(ForeignKey("boards.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="todo")
    # Если исполнитель удаляется — задача остаётся, просто без исполнителя
    assignee_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    deadline: Mapped[Optional[date]] = mapped_column(Date, nullable=True)


# ------------------------------------------------------------ Pydantic-схемы

TaskStatus = Literal["todo", "in_progress", "done"]


class UserCreate(BaseModel):
    email: str = Field(min_length=3, max_length=100, examples=["user@example.com"])
    full_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=6, max_length=72)


class UserOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    email: str
    full_name: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class BoardCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["REST API v2"])


class BoardOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    title: str
    owner_id: int


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["Написать тесты"])
    description: Optional[str] = Field(default=None, max_length=2000)
    assignee_id: Optional[int] = None
    deadline: Optional[date] = None
    status: TaskStatus = "todo"


class TaskUpdate(BaseModel):
    """Все поля необязательны: PATCH меняет только присланные поля."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[TaskStatus] = None
    assignee_id: Optional[int] = None
    deadline: Optional[date] = None


class TaskOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    board_id: int
    title: str
    description: Optional[str]
    status: str
    assignee_id: Optional[int]
    deadline: Optional[date]