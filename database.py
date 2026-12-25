"""SQLite 연결과 세션, 현재 시각."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DB_PATH = Path(__file__).parent / "database.db"
KOREA = timezone(timedelta(hours=9))


def make_engine(path):
    """엔진을 만들고, 연결할 때마다 SQLite의 외래 키 검사를 켠다(기본은 꺼짐)."""
    new_engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})

    @event.listens_for(new_engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys = ON")

    return new_engine


engine = make_engine(DB_PATH)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """모든 ORM 모델의 부모."""


def now() -> datetime:
    """한국 시각. 서버가 어느 나라에 있어도 수업 시각과 바르게 비교된다."""
    return datetime.now(KOREA).replace(tzinfo=None)


def get_db():
    """요청 하나에 세션 하나를 빌려주고, 끝나면 반드시 닫는다(Depends용)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
