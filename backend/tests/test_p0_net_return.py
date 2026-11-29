"""P0-C Actual Net Return Calculator tests."""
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
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_p0c_net_return_calculator_and_price_distinction(client: TestClient):
    fpo_h = _login(client, "fpo_staff")
    farmer1_h = _login(client, "farmer", farmer_id=1)

    orders = client.get("/api/orders", headers=fpo_h).json()
    target_order = next(o for o in orders if o["order_code"] == "ORD-2026-0001")
    oid = target_order["id"]  # ORD-2026-0001: 1800 kg @ Rs 24.5 = 44100.0 (Ref Mkt = 23.2, Offer = 24.5)

    save_res = client.put(
        f"/api/orders/{oid}/net-return",
        headers=fpo_h,
        json={
            "estimated_transport_cost": 1800.0,
            "estimated_loading_cost": 550.0,
            "estimated_commission_cost": 882.0,
            "estimated_storage_cost": 300.0,
            "estimated_wastage_cost": 400.0,
            "estimated_other_expenses": 100.0,
            "actual_transport_cost": 1950.0,
            "actual_loading_cost": 600.0,
            "actual_commission_cost": 882.0,
            "actual_storage_cost": 250.0,
            "wastage_kg": 20.0,
            "actual_other_expenses": 150.0,
            "is_finalized": True,
            "notes": "Post-delivery net return verified.",
        },
    )
    assert save_res.status_code == 200, save_res.text
    bd = save_res.json()
    assert bd["reference_market_price_per_kg"] == 23.2
    assert bd["buyer_offer_price_per_kg"] == 24.5
    assert bd["final_agreed_price_per_kg"] == 24.5
    assert bd["gross_selling_value"] == 44100.0
    # Est expenses: 1800+550+882+300+400+100 = 4032 -> Est Net = 40068
    assert bd["estimated_total_expenses"] == 4032.0
    assert bd["estimated_net_return"] == 40068.0
    # Wastage cost derived from 20 kg * 24.5 = 490.0; Actual = 1950+600+882+250+490+150 = 4322.0 -> Actual Net = 39778.0
    assert bd["actual_wastage_cost"] == 490.0
    assert bd["actual_total_expenses"] == 4322.0
    assert bd["actual_net_return"] == 39778.0
    assert len(bd["itemised_expenses"]) == 6

    # Farmer 1 can read own order net return breakdown
    f_get = client.get(f"/api/orders/{oid}/net-return", headers=farmer1_h)
    assert f_get.status_code == 200
    assert f_get.json()["actual_net_return"] == 39778.0

    # Negative expense validation + wastage > quantity guard
    bad_wastage = client.put(
        f"/api/orders/{oid}/net-return",
        headers=fpo_h,
        json={"wastage_kg": 99999.0},
    )
    assert bad_wastage.status_code == 400
