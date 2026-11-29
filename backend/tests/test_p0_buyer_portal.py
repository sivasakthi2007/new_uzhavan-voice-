"""P0-F Buyer-Side Portal tests: self-registration, FPO verification, crop demand creation, pre-order offers/negotiations, and cross-buyer RBAC isolation."""
import pytest
from fastapi.testclient import TestClient

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, role: str):
    r = client.post("/api/auth/demo-login", json={"role": role})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_p0f_buyer_portal_workflow_and_isolation(client: TestClient):
    fpo_h = _login(client, "fpo_staff")
    demo_buyer_h = _login(client, "buyer")

    # 1. Self-register new Buyer Organization (starts pending)
    reg = client.post(
        "/api/buyers/register",
        json={
            "organization_name": "Kongu Spice & Produce Exports",
            "contact_person": "Prakash M",
            "phone": "9442012345",
            "email": "prakash@konguexports.test",
            "buyer_type": "exporter",
            "location": "Erode",
            "district": "Erode",
        },
    )
    assert reg.status_code == 201, reg.text
    new_buyer_id = reg.json()["buyer"]["id"]
    assert reg.json()["buyer"]["verified_status"] == "pending"
    new_buyer_h = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # 2. FPO verifies the Buyer organization
    ver = client.put(
        f"/api/buyers/{new_buyer_id}/verify",
        headers=fpo_h,
        json={"verified_status": "verified"},
    )
    assert ver.status_code == 200
    assert ver.json()["verified_status"] == "verified"

    prof = client.get("/api/buyer/profile", headers=new_buyer_h)
    assert prof.status_code == 200
    assert prof.json()["verified_status"] == "verified"

    # 3. Buyer creates own Crop Demand requirement
    req_res = client.post(
        "/api/buyer/requirements",
        headers=new_buyer_h,
        json={
            "crop_name": "Banana",
            "variety": "Poovan",
            "quantity_kg": 1500.0,
            "delivery_location": "Erode Cold Pack Hub",
            "buyer_offer_price_per_kg": 30.0,
            "expected_delivery_date": "2027-03-20",
            "quality_specs": "Export Grade A clean bunches",
        },
    )
    assert req_res.status_code == 201, req_res.text

    my_reqs = client.get("/api/buyer/requirements", headers=new_buyer_h).json()
    assert len(my_reqs) == 1
    assert my_reqs[0]["crop_name"] == "Banana"

    # 4. Buyer browses farmer harvest listings, submits pre-order offer, counter-offers
    listings = client.get("/api/harvest-listings?crop_name=Banana", headers=new_buyer_h).json()
    assert len(listings) >= 1
    bid_res = client.post(
        "/api/pre-orders",
        headers=new_buyer_h,
        json={
            "harvest_listing_id": listings[0]["id"],
            "requested_quantity_kg": 400.0,
            "offer_price_per_kg": 29.5,
            "delivery_location": "Erode Cold Pack Hub",
        },
    )
    assert bid_res.status_code == 201, bid_res.text

    # 5. Cross-buyer isolation: New buyer must NOT see Demo Buyer's orders or statements
    new_orders = client.get("/api/orders", headers=new_buyer_h).json()
    assert len(new_orders) == 0

    demo_payments = client.get("/api/payments", headers=demo_buyer_h).json()["payments"]
    assert len(demo_payments) >= 1
    forbidden_stmt = client.get(f"/api/payments/{demo_payments[0]['id']}/statement", headers=new_buyer_h)
    assert forbidden_stmt.status_code == 403
