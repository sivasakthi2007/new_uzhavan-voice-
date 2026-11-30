"""Tests for optional KNOWLEDGE_INGEST_ON_STARTUP behavior during FastAPI lifespan."""
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


def test_knowledge_ingestion_skipped_when_env_missing(monkeypatch):
    monkeypatch.delenv("KNOWLEDGE_INGEST_ON_STARTUP", raising=False)
    with patch("app.main.KnowledgeService.ingest_verified_corpus") as mock_ingest:
        with TestClient(app) as client:
            res = client.get("/api/health")
            assert res.status_code == 200
            assert res.json()["status"] == "healthy"
    mock_ingest.assert_not_called()


def test_knowledge_ingestion_skipped_when_false(monkeypatch):
    monkeypatch.setenv("KNOWLEDGE_INGEST_ON_STARTUP", "false")
    with patch("app.main.KnowledgeService.ingest_verified_corpus") as mock_ingest:
        with TestClient(app) as client:
            res = client.get("/api/health")
            assert res.status_code == 200
    mock_ingest.assert_not_called()


def test_knowledge_ingestion_executed_when_true(monkeypatch):
    monkeypatch.setenv("KNOWLEDGE_INGEST_ON_STARTUP", "true")
    with patch(
        "app.main.KnowledgeService.ingest_verified_corpus",
        return_value={"documents_ingested": 0, "chunks_created": 0},
    ) as mock_ingest:
        with TestClient(app) as client:
            res = client.get("/api/health")
            assert res.status_code == 200
    mock_ingest.assert_called_once_with(force_reindex=False)
