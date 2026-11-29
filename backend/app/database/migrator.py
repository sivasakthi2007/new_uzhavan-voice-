"""Database migration runner supporting SQLite and SQL migrations."""
import sqlite3
from pathlib import Path

from sqlalchemy import text
from app.core.config import BACKEND_DIR, get_settings
from app.database.session import Base, engine


MIGRATIONS_DIR = BACKEND_DIR / "migrations"


def run_migrations() -> None:
    """Apply SQL migrations on SQLite or create schema via SQLAlchemy metadata on other dialects."""
    settings = get_settings()
    import app.models.entities  # noqa: F401 - register ORM metadata

    if settings.DATABASE_URL.startswith("sqlite:///"):
        db_file = Path(settings.DATABASE_URL.replace("sqlite:///", "", 1))
        db_file.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_file))
        try:
            conn.execute("PRAGMA foreign_keys=ON;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    filename TEXT PRIMARY KEY,
                    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            applied = {
                row[0] for row in conn.execute("SELECT filename FROM schema_migrations").fetchall()
            }
            for sql_file in sorted(MIGRATIONS_DIR.glob("*.sql")):
                if sql_file.name not in applied:
                    script = sql_file.read_text(encoding="utf-8")
                    conn.executescript(script)
                    conn.execute(
                        "INSERT INTO schema_migrations (filename) VALUES (?)",
                        (sql_file.name,),
                    )
            conn.commit()
        finally:
            conn.close()
    else:
        Base.metadata.create_all(bind=engine)
        with engine.begin() as conn:
            conn.execute(
                text(
                    "CREATE TABLE IF NOT EXISTS schema_migrations ("
                    "filename VARCHAR(255) PRIMARY KEY, "
                    "applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
                )
            )
