"""P0-A Complete Pre-Order Lifecycle tests: upcoming listings, partial bookings, counter-offers,
overbooking & duplicate protection, cancellation restoration, and order conversion."""
import pytest
from fastapi.testclient import TestClient

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, role: str, farmer_id: int | None = None):
    payload = {"role": role}
    if farmer_id is not None:
        payload["farmer_id"] = farmer_id
    r = client.post("/api/auth/demo-login", json=payload)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_p0a_complete_preorder_lifecycle_and_guards(client: TestClient):
    farmer_h = _login(client, "farmer", farmer_id=1)
    fpo_h = _login(client, "fpo_staff")

    buyers = client.get("/api/buyers", headers=fpo_h).json()
    buyer_id = buyers[0]["id"]

    # 1. Farmer publishes an upcoming harvest listing (3000 kg)
    lst_res = client.post(
        "/api/harvest-listings",
        headers=farmer_h,
        json={
            "crop_name": "Paddy",
            "crop_name_ta": "நெல்",
            "variety": "CR 1009",
            "quality_grade": "A",
            "expected_harvest_date": "2027-02-20",
            "harvest_location": "Orathanadu",
            "district": "Thanjavur",
            "total_available_kg": 3000.0,
            "reference_market_price_per_kg": 23.0,
            "expected_price_per_kg": 25.5,
        },
    )
    assert lst_res.status_code == 201, lst_res.text
    listing = lst_res.json()
    lid = listing["id"]
    assert listing["remaining_quantity_kg"] == 3000.0
    assert listing["listing_status"] == "open"

    # 2. Partial pre-order booking (1200 kg @ Rs 24.0/kg)
    b1_res = client.post(
        "/api/pre-orders",
        headers=fpo_h,
        json={
            "harvest_listing_id": lid,
            "buyer_id": buyer_id,
            "requested_quantity_kg": 1200.0,
            "offer_price_per_kg": 24.0,
            "delivery_location": "Kumbakonam Hub",
            "idempotency_key": f"idem-p0a-{lid}-1",
        },
    )
    assert b1_res.status_code == 201, b1_res.text
    b1 = b1_res.json()
    bid = b1["id"]
    assert b1["booking_status"] == "requested"
    assert b1["listing_remaining_kg"] == 1800.0

    # 3. Duplicate booking guard (both idempotency key and active buyer+listing conflict)
    dup_idem = client.post(
        "/api/pre-orders",
        headers=fpo_h,
        json={
            "harvest_listing_id": lid,
            "buyer_id": buyer_id,
            "requested_quantity_kg": 500.0,
            "offer_price_per_kg": 24.0,
            "delivery_location": "Kumbakonam Hub",
            "idempotency_key": f"idem-p0a-{lid}-1",
        },
    )
    assert dup_idem.status_code == 409

    dup_active = client.post(
        "/api/pre-orders",
        headers=fpo_h,
        json={
            "harvest_listing_id": lid,
            "buyer_id": buyer_id,
            "requested_quantity_kg": 500.0,
            "offer_price_per_kg": 24.0,
            "delivery_location": "Kumbakonam Hub",
        },
    )
    assert dup_active.status_code == 409

    # 4. Counter-offer + quantity negotiation (farmer increases qty to 1500 kg @ Rs 25.0/kg)
    c1 = client.post(
        f"/api/pre-orders/{bid}/offers",
        headers=farmer_h,
        json={
            "proposed_quantity_kg": 1500.0,
            "proposed_price_per_kg": 25.0,
            "message": "Can supply 1500 kg at Rs 25/kg.",
        },
    )
    assert c1.status_code == 200, c1.text
    assert c1.json()["booking_status"] == "negotiating"
    assert c1.json()["listing_remaining_kg"] == 1500.0
    assert len(c1.json()["offers"]) == 2

    # 5. Overbooking prevented when proposing 3500 kg (> remaining + current reserved = 3000)
    over = client.post(
        f"/api/pre-orders/{bid}/offers",
        headers=fpo_h,
        json={
            "proposed_quantity_kg": 3500.0,
            "proposed_price_per_kg": 25.0,
        },
    )
    assert over.status_code == 400
    assert "Overbooking prevented" in over.json()["detail"]

    # 6. Cancellation restores remaining quantity cleanly to 3000 kg
    cancel_res = client.post(
        f"/api/pre-orders/{bid}/cancel",
        headers=fpo_h,
        json={"reason": "Buyer revised schedule"},
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["booking_status"] == "cancelled"
    assert cancel_res.json()["listing_remaining_kg"] == 3000.0

    # 7. Create a second booking after cancellation, try converting before confirmation -> fails 400, confirm -> convert -> succeeds
    b2 = client.post(
        "/api/pre-orders",
        headers=fpo_h,
        json={
            "harvest_listing_id": lid,
            "buyer_id": buyer_id,
            "requested_quantity_kg": 2000.0,
            "offer_price_per_kg": 24.8,
            "delivery_location": "Thanjavur Rice Mill",
        },
    ).json()
    b2_id = b2["id"]
    assert b2["listing_remaining_kg"] == 1000.0

    premature_conv = client.post(f"/api/pre-orders/{b2_id}/convert-to-order", headers=fpo_h)
    assert premature_conv.status_code == 400

    conf = client.post(
        f"/api/pre-orders/{b2_id}/confirm",
        headers=farmer_h,
        json={"agreed_quantity_kg": 2000.0, "agreed_price_per_kg": 25.0},
    )
    assert conf.status_code == 200
    assert conf.json()["booking_status"] == "confirmed"
    assert conf.json()["agreed_price_per_kg"] == 25.0

    conv = client.post(f"/api/pre-orders/{b2_id}/convert-to-order", headers=fpo_h)
    assert conv.status_code == 201, conv.text
    assert conv.json()["total_amount"] == 50000.0
    assert conv.json()["booking"]["booking_status"] == "converted_to_order"

    # Duplicate conversion prevented
    dup_conv = client.post(f"/api/pre-orders/{b2_id}/convert-to-order", headers=fpo_h)
    assert dup_conv.status_code == 409
