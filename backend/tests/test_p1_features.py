"""P1 Improvements Tests: Configurable Qwen3-8B NLP, Tamil ASR/TTS adapters, Explainable Buyer Matching,
Farmer-Buyer Communication & Crop-Wise Income/Expense Ledger."""
import json
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings  # noqa: E402
from app.main import app  # noqa: E402
from app.services.nlp.provider import NLPProviderService  # noqa: E402
from app.services.voice.voice_service import VoiceService  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_p1_qwen3_nlp_hosted_adapter_and_explicit_fallback(monkeypatch):
    class FakeResp:
        def __init__(self, payload):
            self._payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    monkeypatch.setenv("NLP_PROVIDER", "openai_compatible")
    monkeypatch.setenv("NLP_BASE_URL", "https://inference.example.local/v1")
    monkeypatch.setenv("NLP_MODEL", "Qwen/Qwen3-8B")
    get_settings.cache_clear()

    def fake_post(url, headers=None, json=None, timeout=30):
        return FakeResp(
            {
                "choices": [
                    {
                        "message": {
                            "content": '{"semantic_intent":"CROP_HEALTH_ISSUE","intent_confidence":0.91,"language":"ta","original_transcript":"நெல் மஞ்சளா இருக்கு","corrected_transcript":null,"normalized_meaning":"Paddy leaves turning yellow","entities":{"crop_name":"paddy","reported_symptoms":["yellowing leaves"]},"missing_information":["crop_age"],"clarification_required":true,"clarification_field":"crop_age","clarification_question":"பயிர் எத்தனை நாள் ஆகிறது?","safety_flags":[]}'
                        }
                    }
                ]
            }
        )

    monkeypatch.setattr("app.services.nlp.provider.httpx.post", fake_post)
    svc = NLPProviderService()
    res = svc.analyze("நெல் மஞ்சளா இருக்கு", allow_remote_microservice=False)
    assert res.provider_mode == "live_llm"
    assert res.model_name == "Qwen/Qwen3-8B"
    assert res.intent_confidence >= 0.8

    # Simulate endpoint failure: must explicitly report fallback_after_error, never silent Qwen claim
    def failing_post(*args, **kwargs):
        raise RuntimeError("Upstream 503")

    monkeypatch.setattr("app.services.nlp.provider.httpx.post", failing_post)
    err_res = svc.analyze("நெல் மஞ்சளா இருக்கு", allow_remote_microservice=False)
    assert err_res.provider_mode == "fallback_after_error"
    assert "failed" in err_res.provider_notice.lower()

    monkeypatch.delenv("NLP_PROVIDER", raising=False)
    monkeypatch.delenv("NLP_BASE_URL", raising=False)
    get_settings.cache_clear()


def test_p1_tamil_asr_and_tts_configurable_adapters(monkeypatch):
    class FakeAudioResp:
        def __init__(self, data=None, content=b"RIFFWAVE", headers=None):
            self._data = data
            self.content = content
            self.headers = headers or {"content-type": "audio/wav"}

        def raise_for_status(self):
            return None

        def json(self):
            return self._data

    monkeypatch.setenv("ASR_PROVIDER", "huggingface")
    monkeypatch.setenv("ASR_BASE_URL", "https://asr.example.local/transcribe")
    monkeypatch.setenv("TTS_PROVIDER", "huggingface")
    monkeypatch.setenv("TTS_BASE_URL", "https://tts.example.local/synthesize")
    get_settings.cache_clear()

    def fake_voice_post(url, **kwargs):
        if "asr." in url:
            return FakeAudioResp(data={"text": "என் நெல் பயிர் மஞ்சள்"})
        return FakeAudioResp(content=b"FAKE_WAV_BYTES")

    monkeypatch.setattr("app.services.voice.voice_service.httpx.post", fake_voice_post)
    vs = VoiceService()
    caps = vs.get_capabilities()
    assert caps["asr"]["remote_endpoint_active"] is True
    assert caps["tts"]["remote_endpoint_active"] is True

    tr = vs.transcribe_audio(b"123", content_type="audio/webm")
    assert tr["success"] is True
    assert tr["mode"] == "remote_neural_asr"
    assert tr["transcript"] == "என் நெல் பயிர் மஞ்சள்"

    tts = vs.synthesize_speech("வணக்கம்", language="ta")
    assert tts["success"] is True
    assert tts["mode"] == "remote_neural_tts"

    monkeypatch.delenv("ASR_PROVIDER", raising=False)
    monkeypatch.delenv("ASR_BASE_URL", raising=False)
    monkeypatch.delenv("TTS_PROVIDER", raising=False)
    monkeypatch.delenv("TTS_BASE_URL", raising=False)
    get_settings.cache_clear()


def test_p1_matching_trade_messages_and_crop_ledger(client: TestClient):
    f1_h = {"Authorization": f"Bearer {client.post('/api/auth/demo-login', json={'role': 'farmer', 'farmer_id': 1}).json()['access_token']}"}
    f2_h = {"Authorization": f"Bearer {client.post('/api/auth/demo-login', json={'role': 'farmer', 'farmer_id': 2}).json()['access_token']}"}
    b_h = {"Authorization": f"Bearer {client.post('/api/auth/demo-login', json={'role': 'buyer'}).json()['access_token']}"}

    # 1. Explainable Buyer Matching returns ranked rules + explanations
    matches = client.get("/api/matching/explainable", headers=b_h)
    assert matches.status_code == 200
    assert len(matches.json()) >= 1
    top = matches.json()[0]
    assert top["match_score"] > 0
    assert len(top["explanations"]) >= 2

    # 2. Farmer-Buyer Trade Communication & RBAC isolation
    b_bookings = client.get("/api/pre-orders", headers=b_h).json()
    target_booking = next(bk for bk in b_bookings if bk["farmer_id"] == 1)
    bid = target_booking["id"]

    msg_b = client.post(
        "/api/trade-messages",
        headers=b_h,
        json={"booking_id": bid, "message": "Moisture below 14% confirmed?"},
    )
    assert msg_b.status_code == 201
    msg_f = client.post(
        "/api/trade-messages",
        headers=f1_h,
        json={"booking_id": bid, "message": "ஆம், 13.5% ஈரப்பதம் பரிசோதிக்கப்பட்டது."},
    )
    assert msg_f.status_code == 201

    thread = client.get(f"/api/trade-messages?booking_id={bid}", headers=f1_h).json()
    assert len(thread) >= 2

    # Unrelated Farmer 2 blocked from reading Farmer 1's pre-order chat
    forbidden = client.get(f"/api/trade-messages?booking_id={bid}", headers=f2_h)
    assert forbidden.status_code == 403

    # 3. Crop-Wise Income & Expense Ledger
    e1 = client.post(
        "/api/crop-ledger",
        headers=f1_h,
        json={
            "crop_name": "Paddy",
            "entry_type": "expense",
            "category": "Fertilizer & Labor",
            "amount": 6500.0,
            "entry_date": "2026-11-10",
            "notes": "Transplanting & basal manure",
        },
    )
    assert e1.status_code == 201
    e2 = client.post(
        "/api/crop-ledger",
        headers=f1_h,
        json={
            "crop_name": "Paddy",
            "entry_type": "income",
            "category": "Harvest Sale",
            "amount": 44100.0,
            "entry_date": "2026-11-28",
            "notes": "FPO collective lot sale",
        },
    )
    assert e2.status_code == 201

    ledger_res = client.get("/api/crop-ledger", headers=f1_h)
    assert ledger_res.status_code == 200, ledger_res.text
    ledger = ledger_res.json()
    paddy_row = next(s for s in ledger["crop_summary"] if s["crop_name"] == "Paddy")
    assert paddy_row["total_income"] >= 44100.0
    assert paddy_row["total_expense"] >= 6500.0
    assert paddy_row["net_profit"] == round(paddy_row["total_income"] - paddy_row["total_expense"], 2)
