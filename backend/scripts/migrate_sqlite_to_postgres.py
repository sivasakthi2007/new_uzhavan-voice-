"""
UZHAVAN360 SQLite-to-PostgreSQL Data Migration Script (Offline-Prepared, Explicit-Run Only).

Safety Guarantees:
- Opens SQLite source strictly in read-only URI mode (?mode=ro) — never modifies SQLite.
- Verifies all 45 ORM public tables and columns exist BEFORE any writes (both dry-run and execute).
- Enforces empty destination (COUNT(*) == 0 across all 45 tables) BEFORE the first INSERT.
- Runs all inserts, sequence resets, SET CONSTRAINTS ALL IMMEDIATE, and count checks in one transaction.
- Sanitizes SQLAlchemyError messages (table name, exception class, SQLSTATE only — never raw params/PII/URLs).
- Provides reverse-topological rollback SQL without TRUNCATE CASCADE (never auto-executed).
"""
from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import Boolean, DateTime, create_engine, inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.database.session import Base, normalize_database_url
import app.models.entities  # noqa: F401 - register all 45 ORM tables


def get_topological_table_order() -> List[str]:
    """Compute dependency-safe insertion order across all 45 ORM tables."""
    tables = list(Base.metadata.tables.keys())
    deps: Dict[str, set[str]] = {t: set() for t in tables}
    rev: Dict[str, set[str]] = defaultdict(set)

    for tname, table in Base.metadata.tables.items():
        for fk in table.foreign_keys:
            parent = fk.column.table.name
            if parent != tname and parent in deps:
                deps[tname].add(parent)
                rev[parent].add(tname)

    in_deg = {t: len(deps[t]) for t in tables}
    q = deque(sorted(t for t, deg in in_deg.items() if deg == 0))
    order: List[str] = []
    while q:
        cur = q.popleft()
        order.append(cur)
        for nxt in sorted(rev[cur]):
            in_deg[nxt] -= 1
            if in_deg[nxt] == 0:
                q.append(nxt)

    if len(order) != len(tables):
        remaining = sorted(set(tables) - set(order))
        raise RuntimeError(f"Dependency cycle detected in tables: {remaining}")
    return order


def generate_rollback_sql() -> str:
    """Return manual reverse-topological TRUNCATE statements (no CASCADE, never auto-executed)."""
    reverse_order = list(reversed(get_topological_table_order()))
    lines = ["BEGIN;"]
    for tname in reverse_order:
        lines.append(f'TRUNCATE TABLE public."{tname}";')
    lines.append("COMMIT;")
    return "\n".join(lines)


def _safe_db_error(operation: str, table_name: str | None, exc: Exception) -> RuntimeError:
    """Build a sanitized error without exposing raw parameters, PII, credentials, or URLs."""
    orig = getattr(exc, "orig", None)
    sqlstate = getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None)
    target = f" on table 'public.{table_name}'" if table_name else ""
    state_part = f" (SQLSTATE={sqlstate})" if sqlstate else ""
    return RuntimeError(
        f"Database {operation} failed{target}: {type(exc).__name__}{state_part}"
    )


def verify_destination_schema(conn: Any, order: List[str]) -> None:
    """Verify all 45 ORM public tables and required columns exist before any writes."""
    try:
        insp = inspect(conn)
        existing_tables = set(insp.get_table_names(schema="public"))
    except SQLAlchemyError as exc:
        raise _safe_db_error("schema inspection", None, exc) from None

    missing_tables = [t for t in order if t not in existing_tables]
    if missing_tables:
        raise RuntimeError(f"Destination PostgreSQL missing tables: {missing_tables}")

    missing_columns: Dict[str, List[str]] = {}
    for tname in order:
        try:
            dest_cols = {c["name"] for c in insp.get_columns(tname, schema="public")}
        except SQLAlchemyError as exc:
            raise _safe_db_error("column inspection", tname, exc) from None
        required_cols = [c.name for c in Base.metadata.tables[tname].columns]
        missing = [c for c in required_cols if c not in dest_cols]
        if missing:
            missing_columns[tname] = missing

    if missing_columns:
        raise RuntimeError(f"Destination PostgreSQL missing required columns: {missing_columns}")


def _coerce_value(val: Any, sa_type: Any) -> Any:
    """Coerce SQLite raw value to PostgreSQL-compatible Python type based on SQLAlchemy column type."""
    if val is None:
        return None
    if isinstance(sa_type, Boolean):
        if isinstance(val, bool):
            return val
        return bool(int(val))
    if isinstance(sa_type, DateTime):
        if isinstance(val, datetime):
            return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
        s = str(val).strip()
        if not s:
            return None
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return val


def run_migration(sqlite_path: Path, postgres_url: str | None, execute: bool) -> None:
    if not sqlite_path.exists():
        raise FileNotFoundError(f"SQLite file not found: {sqlite_path}")

    ro_uri = f"file:{sqlite_path.resolve().as_posix()}?mode=ro"
    sq_conn = sqlite3.connect(ro_uri, uri=True)
    sq_conn.row_factory = sqlite3.Row

    order = get_topological_table_order()
    source_counts: Dict[str, int] = {}
    coerced_rows: Dict[str, List[Dict[str, Any]]] = {}

    try:
        for tname in order:
            table = Base.metadata.tables[tname]
            cols = [c.name for c in table.columns]
            col_types = {c.name: c.type for c in table.columns}
            col_list = ", ".join(f'"{c}"' for c in cols)
            rows = sq_conn.execute(f'SELECT {col_list} FROM "{tname}"').fetchall()
            source_counts[tname] = len(rows)
            coerced_rows[tname] = [
                {c: _coerce_value(row[c], col_types[c]) for c in cols}
                for row in rows
            ]
    finally:
        sq_conn.close()

    print(f"Prepared {len(order)} ORM tables from read-only SQLite ({sum(source_counts.values())} total rows).")

    if not execute:
        print("DRY-RUN MODE (no PostgreSQL writes performed).")
        if postgres_url:
            try:
                pg_engine = create_engine(normalize_database_url(postgres_url), pool_pre_ping=True, future=True)
                with pg_engine.connect() as conn:
                    verify_destination_schema(conn, order)
                    for tname in order:
                        try:
                            pg_cnt = conn.execute(text(f'SELECT COUNT(*) FROM public."{tname}"')).scalar_one()
                        except SQLAlchemyError as exc:
                            raise _safe_db_error("row count check", tname, exc) from None
                        print(f"  {tname}: sqlite={source_counts[tname]}, postgres={pg_cnt}")
            except SQLAlchemyError as exc:
                raise _safe_db_error("connection", None, exc) from None
        else:
            for tname in order:
                if source_counts[tname] > 0:
                    print(f"  {tname}: sqlite={source_counts[tname]} rows ready")
        return

    if not postgres_url:
        raise ValueError("--postgres-url or DATABASE_URL is required when --execute is set.")

    try:
        pg_engine = create_engine(normalize_database_url(postgres_url), pool_pre_ping=True, future=True)
    except SQLAlchemyError as exc:
        raise _safe_db_error("engine initialization", None, exc) from None

    with pg_engine.begin() as conn:
        # 1. Pre-write schema verification (45 tables + all ORM columns)
        verify_destination_schema(conn, order)

        # 2. Enforce completely empty destination before ANY INSERT
        for tname in order:
            try:
                pg_cnt = conn.execute(text(f'SELECT COUNT(*) FROM public."{tname}"')).scalar_one()
            except SQLAlchemyError as exc:
                raise _safe_db_error("pre-write empty check", tname, exc) from None
            if pg_cnt != 0:
                raise RuntimeError(
                    f"Destination table 'public.{tname}' is not empty (rows={pg_cnt}); aborting before any writes."
                )

        # 3. Insert in topological dependency order and reset identity sequences
        for tname in order:
            rows = coerced_rows[tname]
            if not rows:
                continue
            table = Base.metadata.tables[tname]
            try:
                conn.execute(table.insert(), rows)
            except SQLAlchemyError as exc:
                raise _safe_db_error("insert", tname, exc) from None

            if "id" in table.columns:
                try:
                    conn.execute(
                        text(
                            f"SELECT setval(pg_get_serial_sequence('public.{tname}', 'id'), "
                            f"COALESCE((SELECT MAX(id) FROM public.\"{tname}\"), 1), "
                            f"(SELECT MAX(id) IS NOT NULL FROM public.\"{tname}\"))"
                        )
                    )
                except SQLAlchemyError as exc:
                    raise _safe_db_error("sequence reset", tname, exc) from None

        # 4. Enforce immediate FK constraint validation before commit
        try:
            conn.execute(text("SET CONSTRAINTS ALL IMMEDIATE"))
        except SQLAlchemyError as exc:
            raise _safe_db_error("constraint validation", None, exc) from None

        # 5. Post-migration row count verification inside the same transaction
        mismatches = []
        for tname in order:
            try:
                pg_cnt = conn.execute(text(f'SELECT COUNT(*) FROM public."{tname}"')).scalar_one()
            except SQLAlchemyError as exc:
                raise _safe_db_error("post-write count check", tname, exc) from None
            if pg_cnt != source_counts[tname]:
                mismatches.append((tname, source_counts[tname], pg_cnt))
        if mismatches:
            raise RuntimeError(f"Row count mismatch after migration (rolling back): {mismatches}")

    print(f"Migration committed successfully: {len(order)} tables verified.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate UZHAVAN360 SQLite data to PostgreSQL.")
    parser.add_argument(
        "--sqlite-path",
        type=Path,
        default=Path("data/uzhavan360.db"),
        help="Path to source SQLite database or verified backup.",
    )
    parser.add_argument(
        "--postgres-url",
        default=os.environ.get("DATABASE_URL", ""),
        help="Target PostgreSQL connection URI (only used when --execute or comparing counts).",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Actually write rows to PostgreSQL (omit for safe --dry-run).",
    )
    args = parser.parse_args()
    run_migration(args.sqlite_path, args.postgres_url or None, args.execute)


if __name__ == "__main__":
    main()
