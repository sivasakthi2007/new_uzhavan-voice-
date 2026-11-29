"""Comprehensive Smart Intent Recognition, Fuzzy, Semantic, Context & Calibration Tests."""
import time
from fastapi.testclient import TestClient

from app.main import app


def _auth_headers(client: TestClient, role: str = "farmer", farmer_id: int = 1) -> dict:
    payload = {"role": role}
    if role == "farmer":
        payload["farmer_id"] = farmer_id
    resp = client.post("/api/auth/demo-login", json=payload)
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_smart_intent_10_plus_variations_for_my_farm():
    variations = [
        "My Farm open pannu",
        "Open my farm",
        "My farms",
        "Farm details kaattu",
        "En farm details",
        "Enoda vivasaya nilam",
        "Mai farm open",
        "My form",
        "என் நிலம்",
        "farm farm open pannu",
    ]
    with TestClient(app) as client:
        h = _auth_headers(client, "farmer", 1)
        t0 = time.perf_counter()
        for idx, phrase in enumerate(variations):
            r = client.post(
                "/api/jarvis/turn",
                json={"message": phrase, "session_id": f"farm-var-{idx}"},
                headers=h,
            )
            assert r.status_code == 200, phrase
            d = r.json()
            assert d["navigation"] and d["navigation"]["path"] == "/farmer/farm", (
                f"Failed on '{phrase}': {d}"
            )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        print(f"\n[METRIC] 10 My Farm variations resolved in {elapsed_ms:.1f} ms ({elapsed_ms/len(variations):.1f} ms/req)")


def test_smart_intent_semantic_and_misspelled_orders_payments_and_listing():
    with TestClient(app) as client:
        h = _auth_headers(client, "farmer", 1)

        # Semantic & misspelled order variations
        for phrase in [
            "En order enga irukku?",
            "Order status enna?",
            "En order vandhucha?",
            "Check my order",
            "Ordar status",
        ]:
            r = client.post("/api/jarvis/turn", json={"message": phrase, "session_id": "s-ord"}, headers=h)
            assert r.status_code == 200
            assert r.json()["tool_used"] == "get_orders", f"Failed for '{phrase}': {r.json()}"

        # Misspelled payments
        r_pay = client.post("/api/jarvis/turn", json={"message": "Paymant details", "session_id": "s-pay"}, headers=h)
        assert r_pay.status_code == 200
        assert r_pay.json()["tool_used"] == "get_payment_status"

        # Tamil phonetic transcriptions of English commands
        for phrase, expected_path in [
            ("கோ டு மை ஃபார்ம்", "/farmer/farm"),
            ("பை செல்", "/farmer/market"),
            ("எஃப்பிஓ சப்போர்ட்", "/farmer/support"),
        ]:
            r_ph = client.post("/api/jarvis/turn", json={"message": phrase, "session_id": "s-phon"}, headers=h)
            assert r_ph.status_code == 200
            assert r_ph.json()["navigation"]["path"] == expected_path

        # Semantic produce-listing variations (Category C -> requires confirmation!)
        for idx, phrase in enumerate([
            "Enakku nel sell pannanum",
            "Create a paddy listing",
            "Nel listing podu",
            "Nel vikka listing create pannu",
        ]):
            r = client.post(
                "/api/jarvis/turn",
                json={"message": phrase, "session_id": f"s-sell-{idx}"},
                headers=h,
            )
            assert r.status_code == 200
            d = r.json()
            assert d["active_form"] and d["active_form"]["crop_name"] == "Paddy", f"Failed for '{phrase}': {d}"


def test_contextual_orders_first_one_and_cancel_requires_confirmation():
    with TestClient(app) as client:
        h = _auth_headers(client, "farmer", 1)
        sid = "s-ctx-cancel"

        r1 = client.post("/api/jarvis/turn", json={"message": "My orders open pannu", "session_id": sid}, headers=h)
        assert r1.status_code == 200
        assert r1.json()["navigation"]["path"] == "/farmer/orders"

        r2 = client.post("/api/jarvis/turn", json={"message": "First one details kaattu", "session_id": sid}, headers=h)
        assert r2.status_code == 200
        assert r2.json()["tool_used"] == "get_order_status"
        assert r2.json()["selected_record"] is not None

        r3 = client.post("/api/jarvis/turn", json={"message": "Adha cancel pannu", "session_id": sid}, headers=h)
        assert r3.status_code == 200
        assert r3.json()["requires_confirmation"] is True
        assert r3.json()["action_category"] == "C"


def test_learn_from_correction_pending_clarification_yes_and_no():
    with TestClient(app) as client:
        h = _auth_headers(client, "farmer", 1)

        # Trigger medium-confidence clarification via a slightly noisy/partial phrase
        r_low = client.post(
            "/api/jarvis/turn",
            json={"message": "my farm", "session_id": "s-corr-1", "asr_confidence": 0.48},
            headers=h,
        )
        assert r_low.status_code == 200
        assert r_low.json()["status"] == "clarification"

        # Case A: Medium-confidence clarification flow using partial phrase "vivasaya" (score ~0.72 -> clarify)
        r_med = client.post(
            "/api/jarvis/turn",
            json={"message": "vivasaya", "session_id": "s-corr-yes"},
            headers=h,
        )
        assert r_med.status_code == 200
        assert r_med.json()["status"] == "clarification"
        assert r_med.json()["pending_clarification"] is not None

        r_yes = client.post(
            "/api/jarvis/turn",
            json={"message": "Yes", "session_id": "s-corr-yes"},
            headers=h,
        )
        assert r_yes.status_code == 200
        assert r_yes.json()["navigation"]["path"] == "/farmer/farm"

        # Case B: User corrects "No, Buy Sell"
        r_med2 = client.post(
            "/api/jarvis/turn",
            json={"message": "vivasaya", "session_id": "s-corr-no"},
            headers=h,
        )
        assert r_med2.status_code == 200
        assert r_med2.json()["pending_clarification"] is not None

        r_no = client.post(
            "/api/jarvis/turn",
            json={"message": "No, Buy Sell", "session_id": "s-corr-no"},
            headers=h,
        )
        assert r_no.status_code == 200
        assert r_no.json()["navigation"]["path"] == "/farmer/market"
