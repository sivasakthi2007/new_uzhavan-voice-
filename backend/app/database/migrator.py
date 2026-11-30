"""Database migration runner supporting SQLite dev migrations and read-only PostgreSQL checksum verification."""
import hashlib
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

from sqlalchemy import text
from app.core.config import BACKEND_DIR, ROOT_DIR, get_settings
from app.database.session import engine


MIGRATIONS_DIR = BACKEND_DIR / "migrations"
SUPABASE_MIGRATIONS_DIR = ROOT_DIR / "supabase" / "migrations"


def compute_migration_checksum(sql_text: str) -> str:
    """Compute deterministic SHA-256 checksum for a SQL migration file."""
    normalized = sql_text.replace("\r\n", "\n")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def run_migrations() -> None:
    """Apply local SQLite migrations on startup; never auto-apply or create_all() on PostgreSQL."""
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
        # Production/staging PostgreSQL must use reviewed supabase/migrations/*.sql via
        # Supabase CLI (`supabase db push`) or `psql -v ON_ERROR_STOP=1`, never create_all().
        return


def verify_postgres_migration_checksums(
    migrations_dir: Optional[Path] = None,
    target_engine=None,
) -> Dict[str, List[str]]:
    """Read-only verification of applied PostgreSQL migration checksums against local SQL files."""
    active_engine = target_engine or engine
    sql_dir = migrations_dir or SUPABASE_MIGRATIONS_DIR
    verified: List[str] = []
    pending: List[str] = []

    with active_engine.connect() as conn:
        rows = conn.execute(text("SELECT filename, checksum FROM public.schema_migrations")).fetchall()
        existing: Dict[str, str] = {r[0]: r[1] for r in rows}

    for sql_file in sorted(sql_dir.glob("*.sql")):
        checksum = compute_migration_checksum(sql_file.read_text(encoding="utf-8"))
        if sql_file.name in existing:
            if existing[sql_file.name] != checksum:
                raise ValueError(
                    f"Checksum mismatch for already-applied migration {sql_file.name}: "
                    f"expected {existing[sql_file.name]}, got {checksum}"
                )
            verified.append(sql_file.name)
        else:
            pending.append(sql_file.name)

    return {"verified": verified, "pending": pending}


def apply_postgres_migrations(
    migrations_dir: Optional[Path] = None,
    explicit_approve: bool = False,
    target_engine=None,
) -> List[str]:
    """Disabled for custom SQLAlchemy execution: migrations own their own BEGIN/COMMIT transactions."""
    if not explicit_approve:
        raise PermissionError(
            "PostgreSQL migrations require explicit_approve=True and are never auto-executed on startup."
        )
    raise RuntimeError(
        "Custom SQLAlchemy PostgreSQL migration execution is disabled because supabase/migrations/*.sql "
        "manage their own BEGIN/COMMIT transactions and multi-statement PL/pgSQL blocks. "
        "Execute reviewed migrations using Supabase CLI ('supabase db push') or 'psql -v ON_ERROR_STOP=1'."
    )
