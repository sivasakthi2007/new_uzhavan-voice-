"""Tests for verified FPO Officer & Local Support Network contact discovery (Swipe-to-Call backend)."""
from fastapi.testclient import TestClient

from app.main import app


def _login(client: TestClient, role: str, farmer_id: int | None = None) -> dict:
    payload = {"role": role}
    if farmer_id is not None:
        payload["farmer_id"] = farmer_id
    res = client.post("/api/auth/demo-login", json=payload)
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_support_contacts_discovery_privacy_rbac_and_filters():
    with TestClient(app) as client:
        # 1. Unauthenticated request blocked
        unauth = client.get("/api/support-contacts")
        assert unauth.status_code in (401, 403)

        # 2. Farmer 1 (Thanjavur) sees assigned FPO Officer & ONLY verified Thanjavur local contacts
        f1_h = _login(client, "farmer", farmer_id=1)
        res1 = client.get("/api/support-contacts", headers=f1_h)
        assert res1.status_code == 200, res1.text
        data1 = res1.json()
        assert data1["farmer_location"]["district"] == "Thanjavur"
        assert data1["fpo_officer"]["officer_name"] == "Karthikeyan R"
        assert data1["fpo_officer"]["phone"] == "9443011001"
        assert data1["fpo_officer"]["availability_status"] is not None

        names1 = [c["name"] for c in data1["local_contacts"]]
        assert "Palanivel Murugan" in names1
        assert "Unverified Pending Contact" not in names1
        assert all(c["verification_status"] == "verified" for c in data1["local_contacts"])

        # 3. Farmer 2 (Erode) sees Erode officer (null availability omitted accurately) & Erode local contacts
        f2_h = _login(client, "farmer", farmer_id=2)
        res2 = client.get("/api/support-contacts", headers=f2_h)
        assert res2.status_code == 200
        data2 = res2.json()
        assert data2["fpo_officer"]["officer_name"] == "Muthukumar S"
        assert data2["fpo_officer"]["availability_status"] is None
        assert any(c["district"] == "Erode" for c in data2["local_contacts"])

        # 4. Cross-farmer privacy guard & non-authorized role isolation
        cross = client.get("/api/support-contacts?farmer_id=2", headers=f1_h)
        assert cross.status_code == 403

        buyer_h = _login(client, "buyer")
        assert client.get("/api/support-contacts", headers=buyer_h).status_code == 403

        # 5. Service-type filter and manual location fallback (no fabricated contacts on unmatched district)
        trac = client.get("/api/support-contacts?service_type=tractor_operator", headers=f1_h).json()
        assert len(trac["local_contacts"]) >= 1
        assert all(c["service_type"] == "tractor_operator" for c in trac["local_contacts"])

        empty_area = client.get("/api/support-contacts?district=Madurai", headers=f1_h).json()
        assert empty_area["local_contacts"] == []

        manual_dgl = client.get("/api/support-contacts?district=Dindigul", headers=f1_h).json()
        assert manual_dgl["farmer_location"]["source"] == "manual_override"
        assert any(c["district"] == "Dindigul" for c in manual_dgl["local_contacts"])

        # 6. FPO Staff can register and verify a new local support contact; farmers cannot
        farmer_create = client.post(
            "/api/local-support-contacts",
            headers=f1_h,
            json={
                "service_type": "tractor_operator",
                "service_label_ta": "டிராக்டர்",
                "service_label_en": "Tractor Operator",
                "name": "Unauthorized Add",
                "phone": "9888877777",
                "village": "Orathanadu",
                "district": "Thanjavur",
            },
        )
        assert farmer_create.status_code == 403

        fpo_h = _login(client, "fpo_staff")
        created = client.post(
            "/api/local-support-contacts",
            headers=fpo_h,
            json={
                "service_type": "agri_support",
                "service_label_ta": "கள உதவி",
                "service_label_en": "Agri Support",
                "name": "Verified New Field Tech",
                "phone": "9876500111",
                "village": "Madurai North",
                "district": "Madurai",
                "verification_status": "pending",
            },
        )
        assert created.status_code == 201
        cid = created.json()["id"]
        assert client.get("/api/support-contacts?district=Madurai", headers=f1_h).json()["local_contacts"] == []

        verified = client.put(
            f"/api/local-support-contacts/{cid}/verify",
            headers=fpo_h,
            json={"verification_status": "verified"},
        )
        assert verified.status_code == 200
        after = client.get("/api/support-contacts?district=Madurai", headers=f1_h).json()
        assert len(after["local_contacts"]) == 1
        assert after["local_contacts"][0]["phone"] == "9876500111"

        # 7. Call dialer intent audit logging
        intent = client.post(
            "/api/support-contacts/call-intent",
            headers=f1_h,
            json={"contact_category": "local_support", "contact_id": cid, "farmer_id": 1},
        )
        assert intent.status_code == 200
        assert intent.json()["status"] == "dialer_handoff_logged"
