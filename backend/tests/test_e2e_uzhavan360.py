"""
End-to-End test suite verifying all 25 mandatory UZHAVAN360 workflow steps,
RBAC isolation, RAG knowledge grounding, safety guardrails, and FPO ecosystem operations.
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("KNOWLEDGE_INGEST_ON_STARTUP", "true")
        with TestClient(app) as c:
            yield c


def test_01_health_and_demo_seed(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"
    assert body["live_nlp_configured"] is False
    assert body["nlp_provider"] == "demo_rule_fallback"


def test_02_mandatory_25_step_end_to_end_workflow(client: TestClient):
    # Step 3: Create a farmer profile (receives auth token for that new farmer)
    farmer_res = client.post(
        "/api/farmers",
        json={
            "full_name": "Karthik Velu",
            "tamil_name": "கார்த்திக் வேலு",
            "phone": "9842099999",
            "village": "Thiruvaiyaru",
            "taluk": "Thiruvaiyaru",
            "district": "Thanjavur",
            "preferred_language": "ta",
        },
    )
    assert farmer_res.status_code == 201, farmer_res.text
    farmer_payload = farmer_res.json()
    farmer_id = farmer_payload["farmer"]["id"]
    farmer_headers = {"Authorization": f"Bearer {farmer_payload['access_token']}"}

    # Step 4: Add a farm
    farm_res = client.post(
        "/api/farms",
        headers=farmer_headers,
        json={
            "farm_name": "Cauvery Bank Plot",
            "village": "Thiruvaiyaru",
            "district": "Thanjavur",
            "total_area_acres": 2.5,
            "soil_type": "Alluvial",
            "irrigation_source": "Canal",
        },
    )
    assert farm_res.status_code == 201, farm_res.text
    farm_id = farm_res.json()["id"]

    # Step 5: Add a paddy crop
    crop_res = client.post(
        "/api/crops",
        headers=farmer_headers,
        json={
            "farm_id": farm_id,
            "crop_name": "Paddy",
            "crop_name_ta": "நெல்",
            "variety": "CR 1009",
            "area_acres": 2.0,
            "sowing_date": "2026-10-20",
            "crop_stage": "Tillering",
        },
    )
    assert crop_res.status_code == 201, crop_res.text

    # Step 6-10: Open Vivasayi Kural & enter "En nel payir yellow ah maaruthu."
    turn1 = client.post(
        "/api/nlp/conversation",
        headers=farmer_headers,
        json={"message": "En nel payir yellow ah maaruthu."},
    )
    assert turn1.status_code == 200, turn1.text
    t1 = turn1.json()
    conv_id = t1["conversation_id"]
    assert t1["nlp"]["language"] == "tanglish"
    assert t1["nlp"]["entities"]["crop_name"] == "paddy"
    assert "yellowing leaves" in t1["nlp"]["entities"]["reported_symptoms"]
    assert t1["nlp"]["provider_mode"] == "demo_rule_fallback"
    assert t1["nlp"]["next_action"] == "ask_clarification"
    assert t1["nlp"]["clarification_field"] == "crop_age"

    # Step 11-12: Answer crop age ("35 நாட்கள்.") and preserve context
    turn2 = client.post(
        "/api/nlp/conversation",
        headers=farmer_headers,
        json={"message": "35 நாட்கள்.", "conversation_id": conv_id},
    )
    assert turn2.status_code == 200, turn2.text
    t2 = turn2.json()
    assert t2["extracted_entities"]["crop_name"] == "paddy"
    assert t2["extracted_entities"]["crop_age"] == "35 days"
    assert t2["nlp"]["clarification_field"] == "symptom_distribution"

    # Step 13-14: Answer distribution ("சில செடிகளில் மட்டும்.") -> retrieves verified TNAU/ICAR knowledge & offers expert support
    turn3 = client.post(
        "/api/nlp/conversation",
        headers=farmer_headers,
        json={"message": "சில செடிகளில் மட்டும்.", "conversation_id": conv_id},
    )
    assert turn3.status_code == 200, turn3.text
    t3 = turn3.json()
    assert t3["extracted_entities"]["symptom_distribution"] == "localized (some plants)"
    assert len(t3["citations"]) >= 1
    assert any("TNAU" in c["issuing_organization"] or "ICAR" in c["issuing_organization"] for c in t3["citations"])
    assert t3["offer_expert_support"] is True
    assert "farmer_reported_symptoms" in t3["safety_structure"]
    assert "verified_guidance" in t3["safety_structure"]

    # Step 15: Create a persistent support case
    case_res = client.post(
        "/api/cases",
        headers=farmer_headers,
        json={
            "farmer_id": farmer_id,
            "farm_id": farm_id,
            "conversation_id": conv_id,
            "crop_name": "Paddy",
            "problem_title": "Paddy yellowing leaves at 35 days",
            "original_message": "En nel payir yellow ah maaruthu.",
            "transcript": "En nel payir yellow ah maaruthu.",
            "extracted_details": t3["extracted_entities"],
            "symptoms": ["yellowing leaves"],
            "follow_up_answers": {"crop_age": "35 days", "symptom_distribution": "localized (some plants)"},
            "verified_guidance_summary": t3["safety_structure"]["verified_guidance"][0],
            "requires_expert": True,
            "priority": "high",
        },
    )
    assert case_res.status_code == 201, case_res.text
    case_data = case_res.json()
    case_id = case_data["id"]
    case_code = case_data["case_code"]
    assert case_data["status"] == "New"

    # Security check: farmer CANNOT access another farmer's memory or assign experts
    forbidden_mem = client.get("/api/memory/1", headers=farmer_headers)
    assert forbidden_mem.status_code == 403

    # Step 16-20: Open FPO Staff View, find the case, assign expert, update status, add internal note
    fpo_login = client.post("/api/auth/demo-login", json={"role": "fpo_staff"})
    assert fpo_login.status_code == 200
    fpo_headers = {"Authorization": f"Bearer {fpo_login.json()['access_token']}"}

    search_cases = client.get(f"/api/cases?search={case_code}", headers=fpo_headers)
    assert search_cases.status_code == 200
    assert any(c["id"] == case_id for c in search_cases.json())

    experts_res = client.get("/api/experts", headers=fpo_headers)
    assert experts_res.status_code == 200
    expert_id = experts_res.json()[0]["id"]

    assign_res = client.post(
        f"/api/cases/{case_id}/assign",
        headers=fpo_headers,
        json={"expert_id": expert_id, "assignment_notes": "Check LCC and drainage", "update_status_to": "Assigned"},
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["status"] == "Assigned"

    status_res = client.put(
        f"/api/cases/{case_id}",
        headers=fpo_headers,
        json={"status": "Waiting for Farmer"},
    )
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "Waiting for Farmer"

    note_res = client.post(
        f"/api/cases/{case_id}/updates",
        headers=fpo_headers,
        json={
            "message": "Internal FPO check: verify soil test card before recommending top-dressing.",
            "update_type": "internal_note",
            "is_internal": True,
        },
    )
    assert note_res.status_code == 200

    # Step 21-25: Return to Farmer View, confirm internal note is hidden, submit follow-up, verify persistence
    farmer_case = client.get(f"/api/cases/{case_id}", headers=farmer_headers)
    assert farmer_case.status_code == 200
    fc = farmer_case.json()
    assert fc["status"] == "Waiting for Farmer"
    assert all(u["is_internal"] is False for u in fc["updates"])

    followup_res = client.post(
        f"/api/cases/{case_id}/updates",
        headers=farmer_headers,
        json={
            "message": "வயலில் தேங்கிய தண்ணீரை வடித்துவிட்டேன்.",
            "update_type": "farmer_followup",
        },
    )
    assert followup_res.status_code == 200
    assert any("வயலில் தேங்கிய தண்ணீரை" in u["message"] for u in followup_res.json()["updates"])

    # Verify conversation and memory persistence
    conv_check = client.get(f"/api/conversations/{conv_id}", headers=farmer_headers)
    assert conv_check.status_code == 200
    assert len(conv_check.json()["messages"]) == 6

    mem_check = client.get(f"/api/memory/{farmer_id}", headers=farmer_headers)
    assert mem_check.status_code == 200
    assert len(mem_check.json()["support_cases"]) == 1
    assert len(mem_check.json()["crops"]) == 1


def test_03_fpo_ecosystem_endpoints(client: TestClient):
    fpo_login = client.post("/api/auth/demo-login", json={"role": "fpo_staff"})
    fpo_headers = {"Authorization": f"Bearer {fpo_login.json()['access_token']}"}

    ov = client.get("/api/dashboard/overview", headers=fpo_headers)
    assert ov.status_code == 200
    assert ov.json()["metrics"]["total_farmers"] >= 4

    agg = client.get("/api/aggregation", headers=fpo_headers)
    assert agg.status_code == 200 and len(agg.json()) >= 1

    buyers = client.get("/api/buyers", headers=fpo_headers)
    assert buyers.status_code == 200 and len(buyers.json()) >= 1

    orders = client.get("/api/orders", headers=fpo_headers)
    assert orders.status_code == 200 and len(orders.json()) >= 1

    payments = client.get("/api/payments", headers=fpo_headers)
    assert payments.status_code == 200
    assert payments.json()["live_transactions_enabled"] is False

    vlink = client.get("/api/vlink", headers=fpo_headers)
    assert vlink.status_code == 200
    assert vlink.json()["cross_device_sync_active"] is False

    voice = client.get("/api/voice/capabilities", headers=fpo_headers)
    assert voice.status_code == 200
    assert voice.json()["asr"]["mode"] == "browser_speech_fallback"


def test_04_farm_resources_and_harvest_records(client: TestClient):
    farmer_login = client.post("/api/auth/demo-login", json={"role": "farmer", "farmer_id": 1})
    assert farmer_login.status_code == 200
    f_headers = {"Authorization": f"Bearer {farmer_login.json()['access_token']}"}

    # Demo seeded resources should include seeds, sprayer, and shared FPO tractor
    res_list = client.get("/api/farm-resources", headers=f_headers)
    assert res_list.status_code == 200
    assert len(res_list.json()) >= 3

    # Add a new resource and toggle availability
    created_res = client.post(
        "/api/farm-resources",
        headers=f_headers,
        json={
            "category": "irrigation",
            "subcategory": "pump",
            "item_name": "3HP Borewell Submersible Pump",
            "ownership_type": "farmer_owned",
            "quantity_label": "1 unit",
        },
    )
    assert created_res.status_code == 201
    rid = created_res.json()["id"]

    toggled = client.put(
        f"/api/farm-resources/{rid}",
        headers=f_headers,
        json={"availability_status": "in_use"},
    )
    assert toggled.status_code == 200
    assert toggled.json()["availability_status"] == "in_use"

    # Harvest records list + create
    h_create = client.post(
        "/api/harvest-records",
        headers=f_headers,
        json={
            "crop_name": "Paddy",
            "variety": "ADT 45",
            "harvest_date": "2026-11-28",
            "quantity_kg": 1250.0,
            "quality_grade": "A",
            "storage_location": "Orathanadu Hub",
        },
    )
    assert h_create.status_code == 201
    h_list = client.get("/api/harvest-records", headers=f_headers)
    assert h_list.status_code == 200
    assert any(r["quantity_kg"] == 1250.0 for r in h_list.json())
