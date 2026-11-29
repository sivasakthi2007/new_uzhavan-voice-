"""P0-D Payment Settlement Reconciliation tests: installments, farmer payouts, over-settlement protection & statements."""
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


def test_p0d_reconciliation_ledger_farmer_settlement_and_reminders(client: TestClient):
    fpo_h = _login(client, "fpo_staff")
    farmer1_h = _login(client, "farmer", farmer_id=1)

    buyers = client.get("/api/buyers", headers=fpo_h).json()
    buyer_id = buyers[0]["id"]
    farmer_id = client.get("/api/auth/me", headers=farmer1_h).json()["farmer_id"]

    # Create fresh Order (2000 kg @ Rs 25 = 50,000) -> auto-creates pending Payment
    ord_res = client.post(
        "/api/orders",
        headers=fpo_h,
        json={
            "buyer_id": buyer_id,
            "farmer_id": farmer_id,
            "crop_name": "Paddy",
            "quantity_kg": 2000.0,
            "agreed_price_per_kg": 25.0,
            "delivery_location": "Thanjavur Mill",
        },
    ).json()
    order_code = ord_res["order_code"]

    payments = client.get("/api/payments", headers=fpo_h).json()["payments"]
    p = next(row for row in payments if row["order_code"] == order_code)
    pid = p["id"]

    # 1. Buyer-to-FPO advance (15,000) & partial (20,000) -> 35,000 paid / 15,000 pending
    tx1 = client.post(
        f"/api/payments/{pid}/transactions",
        headers=fpo_h,
        json={
            "direction": "buyer_to_fpo",
            "payment_stage": "advance",
            "amount": 15000.0,
            "payment_mode": "neft_rtgs",
            "transaction_reference": "NEFT-ADV-001",
        },
    )
    assert tx1.status_code == 201, tx1.text
    assert tx1.json()["payment_status"] == "partial"
    assert tx1.json()["buyer_inward_summary"]["pending_from_buyer"] == 35000.0

    tx2 = client.post(
        f"/api/payments/{pid}/transactions",
        headers=fpo_h,
        json={
            "direction": "buyer_to_fpo",
            "payment_stage": "partial",
            "amount": 20000.0,
            "payment_mode": "upi",
            "transaction_reference": "UPI-PART-002",
        },
    )
    assert tx2.status_code == 201
    assert tx2.json()["buyer_inward_summary"]["received_from_buyer"] == 35000.0

    # Prevent overpayment beyond 50,000
    over_pay = client.post(
        f"/api/payments/{pid}/transactions",
        headers=fpo_h,
        json={
            "direction": "buyer_to_fpo",
            "payment_stage": "final",
            "amount": 20000.0,
            "payment_mode": "neft_rtgs",
        },
    )
    assert over_pay.status_code == 400

    # 2. Allocate Farmer Settlement Share (Gross 50,000 - Expenses 3,000 = Net Payable 47,000)
    alloc = client.put(
        f"/api/payments/{pid}/farmer-settlements",
        headers=fpo_h,
        json={
            "settlements": [
                {
                    "farmer_id": farmer_id,
                    "allocated_quantity_kg": 2000.0,
                    "gross_share_amount": 50000.0,
                    "deducted_expenses_amount": 3000.0,
                    "notes": "Post-transport & loading deduction",
                }
            ]
        },
    )
    assert alloc.status_code == 200, alloc.text
    assert alloc.json()["fpo_outward_summary"]["total_farmer_net_payable"] == 47000.0

    # 3. Record FPO-to-Farmer partial payout (30,000) -> 17,000 pending
    f_pay = client.post(
        f"/api/payments/{pid}/transactions",
        headers=fpo_h,
        json={
            "direction": "fpo_to_farmer",
            "payment_stage": "partial",
            "farmer_id": farmer_id,
            "amount": 30000.0,
            "payment_mode": "bank_transfer_tracked",
            "transaction_reference": "FARMER-NEFT-101",
        },
    )
    assert f_pay.status_code == 201, f_pay.text
    assert f_pay.json()["fpo_outward_summary"]["disbursed_to_farmers"] == 30000.0
    assert f_pay.json()["fpo_outward_summary"]["pending_to_farmers"] == 17000.0

    # 4. Send Payment Reminder for remaining 15,000 from buyer
    rem = client.post(
        f"/api/payments/{pid}/reminders",
        headers=fpo_h,
        json={
            "target_role": "buyer",
            "buyer_id": buyer_id,
            "amount_due": 15000.0,
            "due_date": "2027-02-25",
            "message": "Balance ₹15,000 due post-delivery verification.",
        },
    )
    assert rem.status_code == 201
    assert len(rem.json()["reminders"]) == 1
    assert rem.json()["live_transactions_enabled"] is False

    # 5. Farmer 1 can read own settlement statement cleanly
    stmt = client.get(f"/api/payments/{pid}/statement", headers=farmer1_h)
    assert stmt.status_code == 200
    assert len(stmt.json()["transaction_history"]) == 3
