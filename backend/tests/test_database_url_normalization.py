"""Offline unit tests for SQLAlchemy psycopg3 DATABASE_URL normalization in app.database.session."""
import sys
import types
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

from app.database.session import normalize_database_url


def test_normalize_standard_postgresql_url():
    raw = "postgresql://postgres:plainpass@db.fakiadomvgflnjqklrmz.supabase.co:5432/postgres"
    normalized = normalize_database_url(raw)
    assert normalized == "postgresql+psycopg://postgres:plainpass@db.fakiadomvgflnjqklrmz.supabase.co:5432/postgres"
    parsed = make_url(normalized)
    assert parsed.drivername == "postgresql+psycopg"
    assert parsed.host == "db.fakiadomvgflnjqklrmz.supabase.co"
    assert parsed.port == 5432
    assert parsed.database == "postgres"


def test_preserve_already_normalized_psycopg3_url():
    raw = "postgresql+psycopg://postgres:plainpass@db.fakiadomvgflnjqklrmz.supabase.co:5432/postgres"
    assert normalize_database_url(raw) == raw


def test_preserve_sslmode_require_and_query_params():
    raw = "postgresql://postgres:plainpass@db.fakiadomvgflnjqklrmz.supabase.co:5432/postgres?sslmode=require&connect_timeout=10"
    normalized = normalize_database_url(raw)
    parsed = make_url(normalized)
    assert parsed.drivername == "postgresql+psycopg"
    assert parsed.query == {"sslmode": "require", "connect_timeout": "10"}


def test_preserve_url_encoded_password_special_characters():
    raw = "postgresql://postgres:p%40ss%3A%2F%23%24word@db.fakiadomvgflnjqklrmz.supabase.co:5432/postgres?sslmode=require"
    normalized = normalize_database_url(raw)
    assert normalized == "postgresql+psycopg://postgres:p%40ss%3A%2F%23%24word@db.fakiadomvgflnjqklrmz.supabase.co:5432/postgres?sslmode=require"
    parsed = make_url(normalized)
    assert parsed.password == "p@ss:/#$word"


def test_missing_or_empty_database_url_raises_value_error():
    with pytest.raises(ValueError, match="DATABASE_URL"):
        normalize_database_url("")
    with pytest.raises(ValueError, match="DATABASE_URL"):
        normalize_database_url("   ")


def test_invalid_database_url_raises_sqlalchemy_argument_error():
    bad = normalize_database_url("not_a_valid_url")
    with pytest.raises(ArgumentError):
        create_engine(bad)


def test_create_engine_uses_psycopg_dialect_with_mocked_driver(monkeypatch):
    fake_psycopg = types.ModuleType("psycopg")
    fake_psycopg.__path__ = []
    fake_psycopg.__version__ = "3.2.0"
    fake_psycopg.paramstyle = "pyformat"
    fake_psycopg.apilevel = "2.0"
    fake_psycopg.Error = Exception
    fake_psycopg.connect = MagicMock()
    fake_psycopg.adapters = MagicMock()

    fake_adapt = types.ModuleType("psycopg.adapt")
    fake_adapt.AdaptersMap = MagicMock()

    monkeypatch.setitem(sys.modules, "psycopg", fake_psycopg)
    monkeypatch.setitem(sys.modules, "psycopg.adapt", fake_adapt)

    eng = create_engine(
        normalize_database_url("postgresql://postgres:p%40ss@db.example.supabase.co:5432/postgres?sslmode=require"),
        pool_pre_ping=True,
    )
    assert eng.dialect.name == "postgresql"
    assert eng.dialect.driver == "psycopg"
