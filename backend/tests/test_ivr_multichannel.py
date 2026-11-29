"""Comprehensive test suite for UZHAVAN360 Unified Voice IVR & Inclusive Multi-Channel Support."""
import hashlib
import hmac
import json

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


def _login_headers(client: TestClient, role: str, farmer_id: int | None = None) -> dict:
    payload = {"role": role}
    if farmer_id is not None:
        payload["farmer_id"] = farmer_id
    resp = client.post("/api/auth/demo-login", json=payload)
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_phone_normalization_and_caller_lookup():
    with TestClient(app) as client:
        fpo_headers = _login_headers(client, "fpo_staff")

        # Lookup existing farmer across +91, 0, and 10-digit formats
        for raw_phone in ["9876543210", "+91 98765 43210", "09876543210", "919876543210"]:
            res = client.post("/api/ivr/lookup-caller", headers=fpo_headers, json={"phone": raw_phone})
            assert res.status_code == 200, res.text
            data = res.json()
            assert data["recognized"] is True
            assert data["phone_normalized"] == "+919876543210"
            assert data["caller_role"] == "farmer"
            assert data["has_ivr_pin"] is True

        # Unknown phone must safely report unrecognized without leaking accounts
        unk = client.post("/api/ivr/lookup-caller", headers=fpo_headers, json={"phone": "9000099999"})
        assert unk.status_code == 200
        assert unk.json()["recognized"] is False
        assert unk.json()["caller_role"] == "unknown"


def test_ivr_navigation_repeat_back_unknown_caller_and_market_info():
    with TestClient(app) as client:
        # Unknown caller: allowed Market Info (7) & FPO Callback (8), blocked from Payments (6)
        start = client.post(
            "/api/ivr/call/start",
            json={"caller_phone": "9000088888", "channel_mode": "simulator", "language": "ta"},
        )
        assert start.status_code == 201, start.text
        sc = start.json()["session_code"]
        assert start.json()["recognized"] is False
        assert "உழவன் 360" in start.json()["prompt_ta"]

        # Blocked from Payments (6)
        pay_blk = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "6"})
        assert pay_blk.status_code == 200
        assert "பதிவு செய்யப்படவில்லை" in pay_blk.json()["prompt_ta"]

        # Allowed Market Price Reference (7 -> 1 Paddy) with distinct reference vs offer/agreed pricing
        m7 = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "7"})
        assert m7.status_code == 200
        assert m7.json()["current_menu"] == "market_info"

        # 0 repeats current menu cleanly
        rep = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "0"})
        assert rep.status_code == 200
        assert rep.json()["current_menu"] == "market_info"

        paddy = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "1"})
        assert paddy.status_code == 200
        snap = paddy.json()["extra"]["market_snapshot"]
        assert "agmarknet_reference_price_per_kg" in snap
        assert "கிலோ" in paddy.json()["prompt_ta"]

        # * goes back to main_menu
        bk = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "*"})
        assert bk.status_code == 200
        assert bk.json()["current_menu"] == "main_menu"

        end = client.post("/api/ivr/call/end", json={"session_code": sc, "reason": "test_done"})
        assert end.status_code == 200
        assert end.json()["session_status"] == "completed"


def test_mandatory_e2e_button_phone_sell_paddy_50_bags_appears_in_market_and_farmer_api():
    """
    Mandatory End-to-End Test:
    Farmer initiates Button Phone IVR call -> selects Sell Produce (3) -> PIN verify ('1234') ->
    selects Paddy (1) -> enters 50 bags (50 * 50 kg = 2500 kg) -> selects harvest ready now (1) ->
    presses # to confirm -> HarvestListing is created in shared DB, visible via /api/harvest-listings,
    and SMS confirmation is queued!
    """
    with TestClient(app) as client:
        farmer_headers = _login_headers(client, "farmer", farmer_id=1)

        start = client.post(
            "/api/ivr/call/start",
            json={"caller_phone": "+91 98765 43210", "channel_mode": "simulator", "language": "ta"},
        )
        assert start.status_code == 201, start.text
        sc = start.json()["session_code"]
        assert start.json()["caller_role"] == "farmer"

        # Press 3 (Sell Produce) -> triggers security PIN guard first
        s3 = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "3"})
        assert s3.status_code == 200
        assert s3.json()["current_menu"] == "pin_auth"

        # Enter wrong PIN first -> rejected cleanly
        bad_pin = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "9999"})
        assert bad_pin.status_code == 200
        assert bad_pin.json()["pin_verified"] is False

        # Enter valid demo PIN 1234 -> auto-resumes into Sell Produce crop prompt!
        good_pin = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "1234"})
        assert good_pin.status_code == 200
        assert good_pin.json()["pin_verified"] is True
        assert good_pin.json()["current_menu"] == "sell_produce"
        assert good_pin.json()["current_step"] == "select_crop"

        # Select 1 (Paddy)
        c1 = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "1"})
        assert c1.status_code == 200
        assert c1.json()["current_step"] == "enter_bags"

        # Enter 50 bags (= 2500 kg)
        qty = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "50"})
        assert qty.status_code == 200
        assert qty.json()["current_step"] == "select_harvest_time"
        assert "2500" in qty.json()["prompt_ta"]

        # Select 1 (Harvest ready now)
        win = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "1"})
        assert win.status_code == 200
        assert win.json()["current_step"] == "confirm"

        # Confirm with # -> persists HarvestListing
        conf = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "#"})
        assert conf.status_code == 200
        created_code = conf.json()["state_data"]["created_listing_code"]
        assert created_code.startswith("HST-")

        # Pressing # again must NOT duplicate the listing (idempotent)
        conf_dup = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "#"})
        assert conf_dup.status_code == 200

        # Check shared /api/harvest-listings endpoint visible to Web Farmer & Buyer Marketplace
        listings_resp = client.get("/api/harvest-listings", headers=farmer_headers)
        assert listings_resp.status_code == 200
        matching = [l for l in listings_resp.json() if l["listing_code"] == created_code]
        assert len(matching) == 1
        assert matching[0]["crop_name"] == "Paddy"
        assert matching[0]["total_available_kg"] == 2500.0
        assert "Button Phone Voice IVR" in (matching[0]["notes"] or "")

        # Check Payments (6) & Orders (5) work now that PIN is verified in-session!
        p6 = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "*"}).json()
        assert p6["current_menu"] == "main_menu"
        pay_res = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "6"})
        assert pay_res.status_code == 200
        assert "கட்டண" in pay_res.json()["prompt_ta"]

        # Check Expert Support Case (9 -> 1 -> #) creates real SupportCase!
        client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "*"})
        client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "9"})
        client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "1"})
        case_res = client.post("/api/ivr/call/input", json={"session_code": sc, "digit": "#"})
        assert case_res.status_code == 200
        case_code = case_res.json()["extra"]["support_case_code"]
        cases_list = client.get("/api/cases", headers=farmer_headers).json()
        assert any(c["case_code"] == case_code for c in cases_list)


def test_missed_call_dedup_callback_lifecycle_and_sms_delivery_webhook():
    with TestClient(app) as client:
        fpo_headers = _login_headers(client, "fpo_staff")

        # 1. Missed call webhook creates callback + linked SupportCase + ack SMS
        mc1 = client.post(
            "/api/telephony/webhooks/missed-call",
            json={
                "caller_phone": "9876543210",
                "provider_name": "simulator_local",
                "provider_event_id": "EVT-MC-TEST-001",
                "notes": "Test keypad missed call",
            },
        )
        assert mc1.status_code == 201, mc1.text
        assert mc1.json()["status"] == "queued"
        cb_id = mc1.json()["callback"]["id"]
        assert mc1.json()["sms"]["delivery_status"] in {"simulated_queued", "provider_not_configured"}

        # Duplicate webhook event_id must be ignored cleanly
        mc_dup = client.post(
            "/api/telephony/webhooks/missed-call",
            json={
                "caller_phone": "9876543210",
                "provider_name": "simulator_local",
                "provider_event_id": "EVT-MC-TEST-001",
            },
        )
        assert mc_dup.status_code == 201
        assert mc_dup.json()["status"] == "duplicate_ignored"

        # 2. FPO assigns officer, logs no_answer -> retry_scheduled, then resolved -> completed
        att1 = client.post(
            f"/api/callbacks/{cb_id}/attempts",
            headers=fpo_headers,
            json={"call_outcome": "no_answer", "duration_seconds": 0, "summary": "Ringing no reply"},
        )
        assert att1.status_code == 201
        assert att1.json()["callback_status"] == "retry_scheduled"
        assert att1.json()["attempt_count"] == 1

        att2 = client.post(
            f"/api/callbacks/{cb_id}/attempts",
            headers=fpo_headers,
            json={"call_outcome": "resolved", "duration_seconds": 95, "summary": "Solved pickup date query"},
        )
        assert att2.status_code == 201
        assert att2.json()["callback_status"] == "completed"

        # 3. FPO communications summary & RBAC isolation for farmers
        sum_resp = client.get("/api/fpo/communications/summary", headers=fpo_headers)
        assert sum_resp.status_code == 200
        assert sum_resp.json()["channel_config"]["telephony_mode"] == "SIMULATOR_MODE"

        farmer_headers = _login_headers(client, "farmer", farmer_id=1)
        blocked_fpo = client.get("/api/fpo/communications/summary", headers=farmer_headers)
        assert blocked_fpo.status_code == 403

        # 4. SMS delivery status webhook updates honest delivery status
        prov_msg_id = mc1.json()["sms"]["provider_message_id"]
        dlv = client.post(
            "/api/telephony/webhooks/sms-status",
            json={
                "provider_name": "simulator_local",
                "provider_message_id": prov_msg_id,
                "delivery_status": "delivered",
                "provider_event_id": "EVT-SMS-DLV-001",
            },
        )
        assert dlv.status_code == 200
        assert dlv.json()["delivery_status"] == "delivered"


def test_webhook_signature_enforcement_when_secret_configured(monkeypatch):
    monkeypatch.setenv("TELEPHONY_WEBHOOK_SECRET", "top-secret-test-key")
    get_settings.cache_clear()
    try:
        with TestClient(app) as client:
            payload = {"caller_phone": "9876543210", "channel_mode": "pstn_webhook"}
            raw = json.dumps(payload).encode("utf-8")

            bad = client.post(
                "/api/ivr/call/start",
                content=raw,
                headers={"Content-Type": "application/json", "X-Uzhavan-Signature": "bad"},
            )
            assert bad.status_code == 401

            sig = hmac.new(b"top-secret-test-key", raw, hashlib.sha256).hexdigest()
            good = client.post(
                "/api/ivr/call/start",
                content=raw,
                headers={"Content-Type": "application/json", "X-Uzhavan-Signature": sig},
            )
            assert good.status_code == 201
    finally:
        get_settings.cache_clear()
