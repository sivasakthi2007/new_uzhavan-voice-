"""P0-E Transporter Operations tests: registration, verification, vehicle capacity guard, pickup -> loading -> transit -> delivery & cost sync."""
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


def test_p0e_transporter_lifecycle_capacity_and_cost_sync(client: TestClient):
    fpo_h = _login(client, "fpo_staff")

    # 1. Self-register a new Transporter (starts pending)
    reg = client.post(
        "/api/transporters",
        json={
            "full_name": "Selvam Logistics",
            "organization_name": "Delta Haulage",
            "phone": "9443098765",
            "district": "Thanjavur",
            "license_number": "TN49-2021-99881",
        },
    )
    assert reg.status_code == 201, reg.text
    tr_id = reg.json()["transporter"]["id"]
    tr_h = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Add two vehicles: small tractor (1000 kg) and larger lorry (5000 kg)
    v_small = client.post(
        "/api/vehicles",
        headers=tr_h,
        json={"vehicle_number": "TN-49-AA-1111", "vehicle_type": "tractor", "capacity_kg": 1000.0},
    ).json()
    v_big = client.post(
        "/api/vehicles",
        headers=tr_h,
        json={"vehicle_number": "TN-49-AA-2222", "vehicle_type": "lorry", "capacity_kg": 5000.0},
    ).json()

    orders = client.get("/api/orders", headers=fpo_h).json()
    ord_id = orders[0]["id"]  # weight >= 1500/1800 kg

    # 2. FPO creates transport request
    job = client.post(
        "/api/transport-jobs",
        headers=fpo_h,
        json={
            "order_id": ord_id,
            "pickup_location": "Orathanadu Hub",
            "drop_location": "Kumbakonam Mill",
            "scheduled_pickup_at": "2027-02-14 09:00",
            "cargo_weight_kg": 1800.0,
            "estimated_transport_cost": 1850.0,
        },
    )
    assert job.status_code == 201, job.text
    jid = job.json()["id"]

    # 3. Unverified transporter assignment is blocked (400)
    unver = client.put(
        f"/api/transport-jobs/{jid}/assign",
        headers=fpo_h,
        json={"vehicle_id": v_big["id"]},
    )
    assert unver.status_code == 400

    # FPO verifies transporter
    ver = client.put(
        f"/api/transporters/{tr_id}/verify",
        headers=fpo_h,
        json={"verification_status": "verified"},
    )
    assert ver.status_code == 200
    assert ver.json()["verification_status"] == "verified"

    # 4. Over-capacity vehicle (1000 kg < 1800 kg) is rejected (400)
    over_cap = client.put(
        f"/api/transport-jobs/{jid}/assign",
        headers=tr_h,
        json={"vehicle_id": v_small["id"]},
    )
    assert over_cap.status_code == 400
    assert "Over-capacity" in over_cap.json()["detail"]

    # 5. Assign valid lorry (5000 kg) -> pickup_scheduled
    assigned = client.put(
        f"/api/transport-jobs/{jid}/assign",
        headers=tr_h,
        json={"vehicle_id": v_big["id"], "scheduled_pickup_at": "2027-02-14 09:00"},
    )
    assert assigned.status_code == 200
    assert assigned.json()["job_status"] == "pickup_scheduled"

    # Ensure Order cost breakdown exists first so delivery updates actual_transport_cost cleanly
    client.put(f"/api/orders/{ord_id}/net-return", headers=fpo_h, json={"estimated_transport_cost": 1850.0})

    # 6. Transporter executes Loading Confirmation -> In Transit -> Delivered with actual cost 2100.0
    for st, extra in [
        ("loading_confirmed", {"location": "Orathanadu Loading Bay"}),
        ("in_transit", {"location": "Papanasam Highway"}),
        ("delivered", {"location": "Kumbakonam Mill", "actual_transport_cost": 2100.0}),
    ]:
        upd = client.put(
            f"/api/transport-jobs/{jid}/status",
            headers=tr_h,
            json={"job_status": st, **extra},
        )
        assert upd.status_code == 200, upd.text
        assert upd.json()["job_status"] == st

    nr = client.get(f"/api/orders/{ord_id}/net-return", headers=fpo_h).json()
    assert nr["actual_transport_cost"] == 2100.0
