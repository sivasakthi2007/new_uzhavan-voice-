"""Full-System Validation Tests for Vocabulary Audit & Word-to-Action Engine."""
from fastapi.testclient import TestClient

from app.main import app


def _auth_headers(client: TestClient, role: str = "farmer", farmer_id: int = 1) -> dict:
    payload = {"role": role}
    if role == "farmer":
        payload["farmer_id"] = farmer_id
    resp = client.post("/api/auth/demo-login", json=payload)
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_codebase_vocabulary_audit_endpoint():
    with TestClient(app) as client:
        h = _auth_headers(client, "farmer", 1)
        res = client.get("/api/jarvis/vocabulary/audit", headers=h)
        assert res.status_code == 200
        data = res.json()
        print("\n[VOCAB AUDIT]", {k: data[k] for k in ("discovered_routes_count", "discovered_entities_count", "discovered_i18n_labels_count", "total_discovered_terms", "canonical_intelligence_entries", "unmapped_entities")})
        assert data["discovered_routes_count"] >= 15
        assert data["discovered_entities_count"] >= 30
        assert data["total_discovered_terms"] >= 80


def test_single_word_multiword_and_conversational_payment_flows():
    with TestClient(app) as client:
        h = _auth_headers(client, "farmer", 1)
        sid = "s-word-pay"

        # A. Single-word input: "Payment" -> asks contextual question WITHOUT navigating
        r1 = client.post("/api/jarvis/turn", json={"message": "Payment", "session_id": sid}, headers=h)
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["status"] == "clarification"
        assert d1["tool_used"] == "word_topic_clarification"
        assert d1["navigation"] is None

        # User replies "Pending" -> remembers topic "payment" and returns actual DB pending data
        r2 = client.post("/api/jarvis/turn", json={"message": "Pending", "session_id": sid}, headers=h)
        assert r2.status_code == 200
        d2 = r2.json()
        assert d2["tool_used"] == "get_payment_status"
        assert d2["data"]["filter_mode"] == "pending"
        assert d2["navigation"] is None

        # B. Multiword input: "Pending payment" -> direct DB lookup
        r3 = client.post("/api/jarvis/turn", json={"message": "Pending payment", "session_id": "s-multi"}, headers=h)
        assert r3.status_code == 200
        assert r3.json()["tool_used"] == "get_payment_status"
        assert r3.json()["data"]["filter_mode"] == "pending"

        # C. Full conversational input: "Enakku innum payment varala, enna aachu?"
        r4 = client.post(
            "/api/jarvis/turn",
            json={"message": "Enakku innum payment varala, enna aachu?", "session_id": "s-conv"},
            headers=h,
        )
        assert r4.status_code == 200
        d4 = r4.json()
        assert d4["tool_used"] == "get_payment_status"
        assert "Tracking-only" in d4["reply_en"]
        assert d4["navigation"] is None


def test_unknown_word_logged_anonymously_not_auto_added():
    with TestClient(app) as client:
        farmer_h = _auth_headers(client, "farmer", 1)
        fpo_h = _auth_headers(client, "fpo_staff")

        r = client.post("/api/jarvis/turn", json={"message": "Zyxwvut", "session_id": "s-unk"}, headers=farmer_h)
        assert r.status_code == 200
        assert r.json()["status"] == "clarification"

        unk = client.get("/api/jarvis/unknown-terms", headers=fpo_h).json()["unknown_terms"]
        assert any(u["term"] == "Zyxwvut" for u in unk)
