"""Tests for safe PostgreSQL diagnostic logging in /api/health."""
import logging
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.main import app


def test_health_check_logs_exception_class_and_sqlstate_without_secrets(caplog):
    class FakePgError(Exception):
        sqlstate = "28P01"

    secret_uri = "postgresql://postgres.proj123:SuperSecretPass!@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres?sslmode=require"
    orig = FakePgError(f"password authentication failed for user; uri={secret_uri}")
    wrapped = OperationalError(
        statement="SELECT 1",
        params={},
        orig=orig,
    )

    with TestClient(app) as client:
        with caplog.at_level(logging.ERROR, logger="uzhavan360"):
            with patch("app.main.engine.connect", side_effect=wrapped):
                res = client.get("/api/health")

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "degraded"
    assert body["database"] == "disconnected"
    assert "SuperSecretPass!" not in res.text
    assert "pooler.supabase.com" not in res.text

    error_records = [r for r in caplog.records if r.name == "uzhavan360" and r.levelno == logging.ERROR]
    assert len(error_records) == 1
    msg = error_records[0].getMessage()
    assert "Health check database connection failed" in msg
    assert "exc_type=OperationalError" in msg
    assert "sqlstate=28P01" in msg
    assert "SuperSecretPass!" not in caplog.text
    assert "postgres.proj123" not in caplog.text
    assert "pooler.supabase.com" not in caplog.text
    assert error_records[0].exc_info is None


def test_health_check_logs_unknown_sqlstate_when_unavailable(caplog):
    class CustomNetworkError(Exception):
        pass

    err = CustomNetworkError("connection to postgresql://user:TopSecret99@db.example.com:5432/postgres failed")

    with TestClient(app) as client:
        with caplog.at_level(logging.ERROR, logger="uzhavan360"):
            with patch("app.main.engine.connect", side_effect=err):
                res = client.get("/api/health")

    assert res.status_code == 200
    assert res.json()["status"] == "degraded"
    assert res.json()["database"] == "disconnected"

    error_records = [r for r in caplog.records if r.name == "uzhavan360" and r.levelno == logging.ERROR]
    assert len(error_records) == 1
    msg = error_records[0].getMessage()
    assert "exc_type=CustomNetworkError" in msg
    assert "sqlstate=unknown" in msg
    assert "TopSecret99" not in caplog.text
    assert "db.example.com" not in caplog.text


def test_health_check_success_unchanged_and_no_error_logged(caplog):
    with caplog.at_level(logging.ERROR, logger="uzhavan360"):
        with TestClient(app) as client:
            res = client.get("/api/health")

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"
    error_records = [r for r in caplog.records if r.name == "uzhavan360" and r.levelno == logging.ERROR]
    assert error_records == []
