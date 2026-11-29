"""End-to-End & Cross-Channel Acceptance Tests for Unified Global JARVIS AI Voice Ecosystem."""
from fastapi.testclient import TestClient

from app.main import app


def _auth_headers(client: TestClient, role: str = "farmer", farmer_id: int = 1) -> dict:
    payload = {"role": role}
    if role == "farmer":
        payload["farmer_id"] = farmer_id
    resp = client.post("/api/auth/demo-login", json=payload)
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_jarvis_navigation_rbac_and_security_guards():
    with TestClient(app) as client:
        farmer_h = _auth_headers(client, "farmer", 1)

        # 1. Navigate to My Farm
        r1 = client.post(
            "/api/jarvis/turn",
            json={"message": "My Farm open pannu", "session_id": "s-nav-1", "current_route": "/farmer/home"},
            headers=farmer_h,
        )
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["tool_used"] == "navigate_to_page"
        assert d1["navigation"]["path"] == "/farmer/farm"

        # 2. Retrieve actual crop records
        r2 = client.post(
            "/api/jarvis/turn",
            json={"message": "En crop details kaattu", "session_id": "s-nav-1", "current_route": "/farmer/farm"},
            headers=farmer_h,
        )
        assert r2.status_code == 200
        d2 = r2.json()
        assert d2["tool_used"] == "get_crop_records"
        assert isinstance(d2["data"], list) and len(d2["data"]) >= 1

        # 3. RBAC: Farmer cannot open FPO overview
        r3 = client.post(
            "/api/jarvis/turn",
            json={"message": "FPO overview open pannu", "session_id": "s-nav-1"},
            headers=farmer_h,
        )
        assert r3.status_code == 200
        assert r3.json()["status"] == "unauthorized"

        # 4. Security: Never accept UPI PIN / bank password / OTP
        r4 = client.post(
            "/api/jarvis/turn",
            json={"message": "My UPI pin is 9988", "session_id": "s-nav-1"},
            headers=farmer_h,
        )
        assert r4.status_code == 200
        assert r4.json()["status"] == "blocked_security"
        assert r4.json()["action_category"] == "D"


def test_jarvis_multiturn_form_filling_correction_confirmation_and_cross_channel_ivr():
    with TestClient(app) as client:
        farmer_h = _auth_headers(client, "farmer", 1)
        fpo_h = _auth_headers(client, "fpo_staff")
        sid = "s-form-e2e"

        # Step 1: Start harvest listing form
        r1 = client.post(
            "/api/jarvis/turn",
            json={"message": "Nel listing create pannu", "session_id": sid, "current_route": "/farmer/farm"},
            headers=farmer_h,
        )
        assert r1.status_code == 200
        assert r1.json()["active_form"]["crop_name"] == "Paddy"
        assert r1.json()["navigation"]["path"] == "/farmer/market?tab=available"

        # Step 2: Provide quantity ("50 moottai" -> 2500 kg)
        r2 = client.post(
            "/api/jarvis/turn",
            json={"message": "50 moottai", "session_id": sid},
            headers=farmer_h,
        )
        assert r2.status_code == 200
        assert r2.json()["active_form"]["quantity_kg"] == 2500.0

        # Step 3: Provide harvest date ("December 15")
        r3 = client.post(
            "/api/jarvis/turn",
            json={"message": "December 15", "session_id": sid},
            headers=farmer_h,
        )
        assert r3.status_code == 200
        d3 = r3.json()
        assert d3["requires_confirmation"] is True
        assert d3["action_category"] == "C"

        # Step 4: Correct quantity before confirming ("quantity change pannu 60 moottai")
        r4 = client.post(
            "/api/jarvis/turn",
            json={"message": "quantity change pannu 60 moottai", "session_id": sid},
            headers=farmer_h,
        )
        assert r4.status_code == 200
        assert r4.json()["active_form"]["quantity_kg"] == 3000.0
        assert r4.json()["requires_confirmation"] is True

        # Step 5: Explicit confirmation ("ஆமாம்")
        r5 = client.post(
            "/api/jarvis/turn",
            json={"message": "ஆமாம்", "session_id": sid},
            headers=farmer_h,
        )
        assert r5.status_code == 200
        d5 = r5.json()
        assert d5["tool_used"] == "create_harvest_listing"
        listing_code = d5["data"]["listing_code"]
        assert listing_code.startswith("HST-")

        # Step 6: Verify same listing in Farmer API & FPO API
        listings = client.get("/api/harvest-listings?farmer_id=1", headers=farmer_h).json()
        assert any(l["listing_code"] == listing_code and l["total_available_kg"] == 3000.0 for l in listings)
        fpo_listings = client.get("/api/harvest-listings", headers=fpo_h).json()
        assert any(l["listing_code"] == listing_code for l in fpo_listings)

        # Step 7: Cross-channel Button Phone IVR retrieves the same listing via natural Tamil/Tanglish speech!
        ivr_start = client.post("/api/ivr/call/start", json={"caller_phone": "9876543210"}).json()
        sc = ivr_start["session_code"]
        ivr_speech = client.post(
            "/api/ivr/call/input",
            json={"session_code": sc, "speech_text": "En nel listing status sollu"},
        )
        assert ivr_speech.status_code == 200
        assert listing_code in ivr_speech.json()["prompt_en"]
        assert listing_code in ivr_speech.json()["prompt_ta"]


def test_jarvis_noise_confidence_gate_and_order_pronoun_resolution():
    with TestClient(app) as client:
        farmer_h = _auth_headers(client, "farmer", 1)
        sid = "s-noise-orders"

        # Low ASR confidence / noisy environment must ask for clarification in Tamil, never guess
        r_noisy = client.post(
            "/api/jarvis/turn",
            json={
                "message": "50",
                "session_id": sid,
                "asr_confidence": 0.32,
                "audio_quality": {"is_too_noisy": True},
            },
            headers=farmer_h,
        )
        assert r_noisy.status_code == 200
        assert r_noisy.json()["status"] == "clarification"
        assert "சத்தம் அதிகமாக இருக்கிறது" in r_noisy.json()["reply_ta"]

        # Order pronoun resolution ("En orders kaattu" -> "First order open pannu" -> "Adhoda payment status enna?")
        r_orders = client.post(
            "/api/jarvis/turn",
            json={"message": "En orders kaattu", "session_id": sid},
            headers=farmer_h,
        )
        assert r_orders.status_code == 200
        assert r_orders.json()["tool_used"] == "get_orders"

        r_first = client.post(
            "/api/jarvis/turn",
            json={"message": "First order open pannu", "session_id": sid},
            headers=farmer_h,
        )
        assert r_first.status_code == 200
        assert r_first.json()["tool_used"] == "get_order_status"
        assert r_first.json()["selected_record"] is not None

        r_pay = client.post(
            "/api/jarvis/turn",
            json={"message": "Adhoda payment status enna?", "session_id": sid},
            headers=farmer_h,
        )
        assert r_pay.status_code == 200
        assert r_pay.json()["tool_used"] == "get_payment_status"
        assert "Tracking-only" in r_pay.json()["reply_en"]


def test_jarvis_cross_channel_support_case_visibility():
    with TestClient(app) as client:
        farmer_h = _auth_headers(client, "farmer", 1)
        fpo_h = _auth_headers(client, "fpo_staff")
        sid = "s-support-e2e"

        r1 = client.post(
            "/api/jarvis/turn",
            json={"message": "Support request for paddy leaf spot", "session_id": sid},
            headers=farmer_h,
        )
        assert r1.status_code == 200
        assert r1.json()["requires_confirmation"] is True

        r2 = client.post(
            "/api/jarvis/turn",
            json={"message": "", "session_id": sid, "confirm_action": True},
            headers=farmer_h,
        )
        assert r2.status_code == 200
        case_code = r2.json()["data"]["case_code"]

        cases = client.get("/api/cases", headers=fpo_h).json()
        assert any(c["case_code"] == case_code for c in cases)


def test_jarvis_unknown_utterance_google_and_empty_speech_never_500():
    with TestClient(app) as client:
        farmer_h = _auth_headers(client, "farmer", 1)

        # Reproduce exact failing payload from live session: "Google" @ 6% mic level on /farmer/voice
        r_google = client.post(
            "/api/jarvis/turn",
            json={
                "message": "Google",
                "current_route": "/farmer/voice",
                "channel": "smartphone_web",
                "audio_quality": {"inputLevel": 6, "clipping": False, "isTooNoisy": False, "speechActive": False},
            },
            headers=farmer_h,
        )
        assert r_google.status_code == 200
        assert r_google.json()["status"] in {"ok", "clarification"}

        # Empty speech must return structured clarification, never 500
        r_empty = client.post(
            "/api/jarvis/turn",
            json={"message": "   ", "current_route": "/farmer/voice"},
            headers=farmer_h,
        )
        assert r_empty.status_code == 200
        assert r_empty.json()["status"] == "clarification"
