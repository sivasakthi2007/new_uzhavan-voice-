"""Offline unit tests for SQLite-to-PostgreSQL migration safety guards."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.exc import IntegrityError

from app.database.session import Base
import app.models.entities  # noqa: F401
import scripts.migrate_sqlite_to_postgres as m


BACKUP_DB = Path("data/backups/uzhavan360_backup_20261130_192643.db")


def _build_mock_pg_engine(
    *,
    existing_tables=None,
    missing_column=None,
    initial_counts=None,
    fail_insert_table=None,
):
    all_tables = list(Base.metadata.tables.keys())
    tables_present = set(all_tables if existing_tables is None else existing_tables)
    counts = {t: 0 for t in all_tables}
    if initial_counts:
        counts.update(initial_counts)

    inserted_tables = []
    executed_sql = []
    committed = {"done": False}
    rolled_back = {"done": False}

    mock_insp = MagicMock()
    mock_insp.get_table_names.return_value = list(tables_present)

    def fake_get_columns(tname, schema="public"):
        cols = [{"name": c.name} for c in Base.metadata.tables[tname].columns]
        if missing_column and missing_column[0] == tname:
            cols = [c for c in cols if c["name"] != missing_column[1]]
        return cols

    mock_insp.get_columns.side_effect = fake_get_columns

    mock_conn = MagicMock()

    def fake_execute(stmt, params=None):
        sql_str = str(stmt)
        executed_sql.append(sql_str)
        res = MagicMock()
        if "SELECT COUNT(*)" in sql_str:
            tname = sql_str.split('public."')[1].split('"')[0]
            res.scalar_one.return_value = counts.get(tname, 0)
        elif hasattr(stmt, "table"):
            tname = stmt.table.name
            if fail_insert_table == tname:
                orig = Exception("duplicate key value violates unique constraint")
                orig.sqlstate = "23505"
                raise IntegrityError(
                    "INSERT INTO users ...",
                    {"email": "secret.farmer@example.com", "password_hash": "pbkdf2_sha256$salt$hash"},
                    orig,
                )
            inserted_tables.append(tname)
            counts[tname] = counts.get(tname, 0) + len(params or [])
        return res

    mock_conn.execute.side_effect = fake_execute

    class _TxCtx:
        def __enter__(self):
            return mock_conn

        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type is not None:
                rolled_back["done"] = True
            else:
                committed["done"] = True
            return False

    mock_engine = MagicMock()
    mock_engine.begin.return_value = _TxCtx()
    mock_engine.connect.return_value.__enter__.return_value = mock_conn
    mock_engine.connect.return_value.__exit__.return_value = False

    return mock_engine, mock_insp, inserted_tables, executed_sql, committed, rolled_back


def test_dry_run_against_verified_backup():
    m.run_migration(BACKUP_DB, postgres_url=None, execute=False)


def test_missing_table_aborts_before_insert():
    all_tables = list(Base.metadata.tables.keys())
    mock_engine, mock_insp, inserted, _, committed, rolled_back = _build_mock_pg_engine(
        existing_tables=[t for t in all_tables if t != "crops"]
    )
    with patch.object(m, "create_engine", return_value=mock_engine), patch.object(m, "inspect", return_value=mock_insp):
        with pytest.raises(RuntimeError, match="missing tables: \\['crops'\\]"):
            m.run_migration(BACKUP_DB, postgres_url="postgresql+psycopg://u:p@host:5432/db", execute=True)
    assert inserted == []
    assert committed["done"] is False
    assert rolled_back["done"] is True


def test_missing_column_aborts_before_insert():
    mock_engine, mock_insp, inserted, _, committed, rolled_back = _build_mock_pg_engine(
        missing_column=("farmers", "village")
    )
    with patch.object(m, "create_engine", return_value=mock_engine), patch.object(m, "inspect", return_value=mock_insp):
        with pytest.raises(RuntimeError, match="village"):
            m.run_migration(BACKUP_DB, postgres_url="postgresql+psycopg://u:p@host:5432/db", execute=True)
    assert inserted == []
    assert committed["done"] is False
    assert rolled_back["done"] is True


def test_non_empty_destination_and_second_run_blocked_before_inserts():
    # First run succeeds
    mock_engine, mock_insp, inserted, executed_sql, committed, rolled_back = _build_mock_pg_engine()
    with patch.object(m, "create_engine", return_value=mock_engine), patch.object(m, "inspect", return_value=mock_insp):
        m.run_migration(BACKUP_DB, postgres_url="postgresql+psycopg://u:p@host:5432/db", execute=True)
    assert committed["done"] is True
    assert "SET CONSTRAINTS ALL IMMEDIATE" in executed_sql
    assert executed_sql.index("SET CONSTRAINTS ALL IMMEDIATE") > 0

    # Second run against now-populated destination is blocked BEFORE any INSERT
    inserted.clear()
    committed["done"] = False
    rolled_back["done"] = False
    with patch.object(m, "create_engine", return_value=mock_engine), patch.object(m, "inspect", return_value=mock_insp):
        with pytest.raises(RuntimeError, match="is not empty"):
            m.run_migration(BACKUP_DB, postgres_url="postgresql+psycopg://u:p@host:5432/db", execute=True)
    assert inserted == []
    assert committed["done"] is False
    assert rolled_back["done"] is True


def test_insert_failure_rolls_back_and_sanitizes_pii_and_secrets():
    mock_engine, mock_insp, _, _, committed, rolled_back = _build_mock_pg_engine(
        fail_insert_table="users"
    )
    fake_url = "postgresql+psycopg://secret_user:SuperSecretPass123@db.example.com:5432/postgres"
    with patch.object(m, "create_engine", return_value=mock_engine), patch.object(m, "inspect", return_value=mock_insp):
        with pytest.raises(RuntimeError) as exc_info:
            m.run_migration(BACKUP_DB, postgres_url=fake_url, execute=True)

    msg = str(exc_info.value)
    assert "public.users" in msg
    assert "IntegrityError" in msg
    assert "SQLSTATE=23505" in msg
    assert "secret.farmer@example.com" not in msg
    assert "pbkdf2_sha256" not in msg
    assert "SuperSecretPass123" not in msg
    assert committed["done"] is False
    assert rolled_back["done"] is True


def test_rollback_sql_has_no_cascade_and_is_reverse_topological():
    sql = m.generate_rollback_sql()
    assert "CASCADE" not in sql.upper()
    assert sql.startswith("BEGIN;")
    assert sql.strip().endswith("COMMIT;")
    # Child table 'crops' must appear before parent 'farms' and 'farmers'
    assert sql.index('public."crops"') < sql.index('public."farms"')
    assert sql.index('public."farms"') < sql.index('public."farmers"')
