"""Tests for Multi-Dataset Pipeline, 5-Layer Mistake Correction, A-to-E Evaluation & Acceptance Commands."""
from fastapi.testclient import TestClient

from app.main import app
from app.services.jarvis.dataset_pipeline import (
    DATASET_CATALOG,
    load_and_validate_domain_dataset,
)
from app.services.jarvis.evaluation_runner import run_ablation_evaluation
from app.services.jarvis.mistake_corrector import MistakeCorrectionEngine


def _auth_headers(client: TestClient, role: str = "farmer", farmer_id: int = 1) -> dict:
    payload = {"role": role}
    if role == "farmer":
        payload["farmer_id"] = farmer_id
    resp = client.post("/api/auth/demo-login", json=payload)
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_dataset_validation_and_speaker_separation():
    assert len(DATASET_CATALOG) >= 6
    ds = load_and_validate_domain_dataset()
    assert ds["valid_count"] >= 15
    assert ds["removed_corrupt"] == 0
    assert ds["speaker_leakage_detected"] is False
    assert all(r["source"] == "synthetic_text_variation" for r in ds["splits"]["test"])


def test_mistake_correction_layers_and_unrelated_safety():
    eng = MistakeCorrectionEngine()

    # Preserve original_transcript separately from corrected_transcript
    r1 = eng.correct("Mai farm open pannu", current_route="/farmer/home", user_role="farmer")
    assert r1["original_transcript"] == "Mai farm open pannu"
    assert "My Farm" in r1["corrected_transcript"]
    assert r1["changed"] is True

    r2 = eng.correct("Buy sal open pannu", current_route="/farmer/home", user_role="farmer")
    assert "Buy Sell" in r2["corrected_transcript"]

    r3 = eng.correct("Paymant details", current_route="/farmer/home", user_role="farmer")
    assert "Payment" in r3["corrected_transcript"]

    # Context guard: never force unrelated terms ("Spiderman") into farm/crop words
    r_unrel = eng.correct("Spiderman", current_route="/farmer/home", user_role="farmer")
    assert r_unrel["corrected_transcript"] == "Spiderman"
    assert r_unrel["changed"] is False


def test_ablation_evaluation_metrics():
    metrics = run_ablation_evaluation()
    print("\n[EVAL METRICS]", metrics)
    assert metrics["speaker_leakage_detected"] is False
    assert metrics["corrected_wer"] < metrics["raw_wer"]
    assert metrics["stage_e_full_pipeline_intent_accuracy"] >= metrics["stage_a_exact_intent_accuracy"]
    assert metrics["stage_e_full_pipeline_intent_accuracy"] >= 0.90
    assert metrics["false_correction_on_unrelated_term"] is False


def test_final_7_acceptance_commands_through_jarvis_api():
    with TestClient(app) as client:
        h = _auth_headers(client, "farmer", 1)

        # 1. "Mai farm open pannu." -> /farmer/farm
        r1 = client.post("/api/jarvis/turn", json={"message": "Mai farm open pannu."}, headers=h).json()
        assert r1["navigation"]["path"] == "/farmer/farm"
        assert r1["original_transcript"] == "Mai farm open pannu."

        # 2. "My form kaattu." -> /farmer/farm
        r2 = client.post("/api/jarvis/turn", json={"message": "My form kaattu."}, headers=h).json()
        assert r2["navigation"]["path"] == "/farmer/farm"

        # 3. "Enakku nel vikka venum." -> CREATE_HARVEST_LISTING (Paddy)
        r3 = client.post("/api/jarvis/turn", json={"message": "Enakku nel vikka venum.", "session_id": "acc-3"}, headers=h).json()
        assert r3["active_form"]["crop_name"] == "Paddy"

        # 4. "Nel listing podu." -> CREATE_HARVEST_LISTING (Paddy)
        r4 = client.post("/api/jarvis/turn", json={"message": "Nel listing podu.", "session_id": "acc-4"}, headers=h).json()
        assert r4["active_form"]["crop_name"] == "Paddy"

        # 5. "En order enga irukku?" -> GET_ORDERS (/farmer/orders)
        r5 = client.post("/api/jarvis/turn", json={"message": "En order enga irukku?"}, headers=h).json()
        assert r5["tool_used"] == "get_orders"

        # 6. "Payment details kaattu." -> GET_PAYMENTS
        r6 = client.post("/api/jarvis/turn", json={"message": "Payment details kaattu."}, headers=h).json()
        assert r6["tool_used"] == "get_payment_status"

        # 7. "Buy sal open pannu." -> /farmer/market
        r7 = client.post("/api/jarvis/turn", json={"message": "Buy sal open pannu."}, headers=h).json()
        assert r7["navigation"]["path"] == "/farmer/market"
