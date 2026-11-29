"""Unit and acceptance tests for the upgraded multilingual, error-tolerant UZHAVAN360 NLP engine."""
import pytest
from fastapi.testclient import TestClient

from app.main import app  # noqa: E402
from app.services.nlp.provider import NLPProviderService  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_paraphrased_same_meaning_utterances():
    svc = NLPProviderService()
    samples = [
        "என் நெல் பயிர் மஞ்சளா மாறுது",
        "நெல்லு மஞ்சள் கலரா இருக்கு",
        "Nel payir yellow ah irukku",
        "Nel manjala poiduchu",
        "என் பயிர் கலர் மாறிப்போச்சு",
    ]
    for msg in samples:
        res = svc.analyze(msg, allow_remote_microservice=False)
        assert res.semantic_intent == "CROP_HEALTH_ISSUE", f"Failed for: {msg}"
        assert res.clarification_required is True
        assert res.original_transcript == msg


def test_spelling_typos_and_pronunciation_variations():
    svc = NLPProviderService()
    r1 = svc.analyze("En nellllu payir yelllloww ah maaruthu", allow_remote_microservice=False)
    assert r1.semantic_intent == "CROP_HEALTH_ISSUE"
    assert r1.entities.crop_name == "paddy"
    assert "yellowing leaves" in r1.entities.reported_symptoms

    r2 = svc.analyze("Nellu vayal la puluvu vilundhuruku", allow_remote_microservice=False)
    assert r2.semantic_intent == "CROP_HEALTH_ISSUE"
    assert r2.entities.crop_name == "paddy"
    assert "pest / insect attack" in r2.entities.reported_symptoms


def test_structured_entity_extraction_with_area_and_duration():
    svc = NLPProviderService()
    res = svc.analyze("En 2 acre nel payir 3 naala yellow ah irukku.", allow_remote_microservice=False)
    assert res.semantic_intent == "CROP_HEALTH_ISSUE"
    assert res.entities.crop_name == "paddy"
    assert res.entities.land_area == "2 acres"
    assert res.entities.symptom_duration == "3 days"
    assert "yellowing leaves" in res.entities.reported_symptoms


def test_asr_low_confidence_never_guesses_silently():
    svc = NLPProviderService()
    res = svc.analyze(
        "En nel payir yellow ah maaruthu",
        asr_result={
            "hypotheses": [
                {"transcript": "En nel payir yellow ah maaruthu", "confidence": 0.52},
                {"transcript": "En ell payir yellow ah maaruthu", "confidence": 0.49},
            ],
            "word_confidences": [
                {"word": "En", "confidence": 0.94},
                {"word": "nel", "confidence": 0.41},
                {"word": "payir", "confidence": 0.89},
            ],
        },
        allow_remote_microservice=False,
    )
    assert "low_asr_word_confidence" in res.safety_flags
    assert res.clarification_required is True
    assert res.clarification_field == "asr_confirmation"
    assert res.entities.crop_name is None  # Did not silently commit uncertain word


def test_low_confidence_unknown_intent_does_not_guess():
    svc = NLPProviderService()
    res = svc.analyze("xyz blabla test random", allow_remote_microservice=False)
    assert res.semantic_intent == "UNKNOWN_INTENT"
    assert res.decision_tier == "low"
    assert res.clarification_required is True
    assert "low_confidence_no_guess" in res.safety_flags


def test_high_risk_chemical_query_requires_expert():
    svc = NLPProviderService()
    res = svc.analyze(
        "நெல் பூச்சிக்கு எந்த பூச்சிக்கொல்லி அளவு எவ்வளவு தெளிக்கணும்",
        allow_remote_microservice=False,
    )
    assert "high_risk_chemical_or_dosage_query" in res.safety_flags
    assert res.requires_expert is True


def test_context_aware_multiturn_and_memory_followup(client: TestClient):
    # Demo farmer 2 (Lakshmi) already has 1 open seeded case (UZH-2026-0001)
    login = client.post("/api/auth/demo-login", json={"role": "farmer", "farmer_id": 2})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # 1. Context-aware multi-turn: missing crop -> "நெல்." -> "மூணு நாள்."
    t1 = client.post(
        "/api/nlp/conversation",
        headers=headers,
        json={"message": "என் பயிர் மஞ்சளா மாறுது."},
    ).json()
    assert t1["nlp"]["clarification_field"] == "crop_name"
    cid = t1["conversation_id"]

    t2 = client.post(
        "/api/nlp/conversation",
        headers=headers,
        json={"message": "நெல்.", "conversation_id": cid},
    ).json()
    assert t2["extracted_entities"]["crop_name"] == "paddy"
    assert t2["nlp"]["clarification_field"] == "crop_age"

    t3 = client.post(
        "/api/nlp/conversation",
        headers=headers,
        json={"message": "மூணு நாள்.", "conversation_id": cid},
    ).json()
    assert t3["extracted_entities"]["crop_name"] == "paddy"
    assert t3["extracted_entities"]["symptom_duration"] == "3 days"

    # 2. Memory follow-up referencing previous issue
    mem_turn = client.post(
        "/api/nlp/conversation",
        headers=headers,
        json={"message": "நேத்து சொன்ன பிரச்சினை இன்னும் இருக்கு"},
    ).json()
    assert mem_turn["nlp"]["semantic_intent"] == "FOLLOW_UP"
    assert "UZH-2026-0001" in mem_turn["reply_text"]
