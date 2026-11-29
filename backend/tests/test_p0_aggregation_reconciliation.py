"""P0-B Tests: FPO Aggregation Quality Verification, Farmer-Wise Order Allocation & Reconciliation."""
import pytest
from fastapi.testclient import TestClient

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login_fpo(client: TestClient):
    r = client.post("/api/auth/demo-login", json={"role": "fpo_staff"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_p0b_quality_verification_allocation_and_reconciliation(client: TestClient):
    fpo_h = _login_fpo(client)
    farmers = client.get("/api/farmers", headers=fpo_h).json()
    buyers = client.get("/api/buyers", headers=fpo_h).json()

    # 1. Create an aggregation pool with 2000 expected / 1800 committed
    grp = client.post(
        "/api/aggregation",
        headers=fpo_h,
        json={
            "crop_name": "Paddy",
            "variety": "ADT 45",
            "village": "Orathanadu",
            "district": "Thanjavur",
            "target_quantity_kg": 2500.0,
            "target_harvest_date": "2027-02-28",
            "items": [
                {
                    "farmer_id": farmers[0]["id"],
                    "expected_quantity_kg": 2000.0,
                    "committed_quantity_kg": 1800.0,
                    "grade": "A",
                }
            ],
        },
    )
    assert grp.status_code == 201
    gid = grp.json()["id"]

    rec1 = client.get(f"/api/aggregation/{gid}/reconciliation", headers=fpo_h).json()
    item_id = rec1["farmer_lots"][0]["aggregation_item_id"]

    # 2. Quality verification: actual verified weighed grain is 1720 kg (variance = -280 kg vs expected)
    ver = client.put(
        f"/api/aggregation-items/{item_id}/verify",
        headers=fpo_h,
        json={
            "verified_quantity_kg": 1720.0,
            "grade": "A",
            "moisture_pct": 13.4,
            "verification_status": "verified",
            "inspector_notes": "Cleaned and sun-dried below 14% moisture.",
        },
    )
    assert ver.status_code == 200, ver.text
    vr = ver.json()
    assert vr["total_verified_kg"] == 1720.0
    assert vr["expected_vs_actual_variance_kg"] == -280.0
    assert vr["remaining_unallocated_kg"] == 1720.0

    # 3. Create an Order for 1000 kg and allocate 1000 kg from farmer item -> remaining 720 kg
    ord_res = client.post(
        "/api/orders",
        headers=fpo_h,
        json={
            "buyer_id": buyers[0]["id"],
            "aggregation_group_id": gid,
            "crop_name": "Paddy",
            "quantity_kg": 1000.0,
            "agreed_price_per_kg": 25.0,
            "delivery_location": "Kumbakonam Mill",
        },
    ).json()
    oid = ord_res["id"]

    alloc = client.post(
        f"/api/aggregation/{gid}/allocate",
        headers=fpo_h,
        json={
            "order_id": oid,
            "allocations": [{"aggregation_item_id": item_id, "allocated_quantity_kg": 1000.0}],
        },
    )
    assert alloc.status_code == 201, alloc.text
    ar = alloc.json()
    assert ar["total_allocated_kg"] == 1000.0
    assert ar["remaining_unallocated_kg"] == 720.0
    assert ar["allocations"][0]["gross_amount"] == 25000.0

    # 4. Over-allocation prevented (trying to verify below already-allocated 1000 kg -> 400; allocating > order -> 400)
    bad_ver = client.put(
        f"/api/aggregation-items/{item_id}/verify",
        headers=fpo_h,
        json={"verified_quantity_kg": 800.0, "grade": "A", "verification_status": "verified"},
    )
    assert bad_ver.status_code == 400

    over_alloc = client.post(
        f"/api/aggregation/{gid}/allocate",
        headers=fpo_h,
        json={
            "order_id": oid,
            "allocations": [{"aggregation_item_id": item_id, "allocated_quantity_kg": 200.0}],
        },
    )
    assert over_alloc.status_code == 400
