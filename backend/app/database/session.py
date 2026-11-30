"""SQLAlchemy database engine and session management (SQLite + PostgreSQL ready)."""
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base declarative class for all UZHAVAN360 ORM models."""


def normalize_database_url(raw_url: str) -> str:
    """Normalize standard postgresql:// URLs to postgresql+psycopg:// without altering credentials or query params."""
    url = (raw_url or "").strip()
    if not url:
        raise ValueError("DATABASE_URL is required and cannot be empty")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    return url


settings = get_settings()
effective_database_url = normalize_database_url(settings.DATABASE_URL)

# Ensure local SQLite data directory exists
if effective_database_url.startswith("sqlite:///"):
    db_path = Path(effective_database_url.replace("sqlite:///", "", 1))
    db_path.parent.mkdir(parents=True, exist_ok=True)

connect_args = {"check_same_thread": False} if effective_database_url.startswith("sqlite") else {}

engine = create_engine(
    effective_database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    future=True,
)

if effective_database_url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
