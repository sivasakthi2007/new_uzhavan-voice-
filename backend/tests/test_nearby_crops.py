"""Privacy, coordinate validation, and authorization tests for Nearby Crops."""
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.core.security import create_access_token, hash_password
from app.database.session import Base, get_db
from app.main import app
from app.models.entities import Crop, Farm, Farmer, User
from app.services.nearby_crops_service import is_valid_coordinate_pair


def _make_isolated_db(with_consent_cols: bool = True):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    if with_consent_cols:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE farmers ADD COLUMN share_cultivation_nearby BOOLEAN NOT NULL DEFAULT 0"))
            conn.execute(text("ALTER TABLE farmers ADD COLUMN share_area_nearby BOOLEAN NOT NULL DEFAULT 0"))
            conn.execute(text("ALTER TABLE farmers ADD COLUMN nearby_locality_label VARCHAR(150)"))
    return engine, sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _seed_nearby_scenario(SessionMaker):
    db = SessionMaker()
    u_viewer = User(username="viewer_f", phone="9000000001", password_hash=hash_password("p"), role="farmer", full_name="Viewer", is_active=True)
    u_optin = User(username="optin_f", phone="9000000002", password_hash=hash_password("p"), role="farmer", full_name="OptIn Farmer", is_active=True)
    u_optout = User(username="optout_f", phone="9000000003", password_hash=hash_password("p"), role="farmer", full_name="OptOut Farmer", is_active=True)
    u_buyer = User(username="buyer_u", phone="9000000004", password_hash=hash_password("p"), role="buyer", full_name="Buyer", is_active=True)
    db.add_all([u_viewer, u_optin, u_optout, u_buyer])
    db.flush()

    f_viewer = Farmer(user_id=u_viewer.id, full_name="Viewer", phone="9000000001", village="Pattukkottai", district="Thanjavur", is_active=True, is_demo=False)
    f_optin = Farmer(user_id=u_optin.id, full_name="OptIn Farmer", phone="9000000002", village="Orathanadu", district="Thanjavur", is_active=True, is_demo=False)
    f_optout = Farmer(user_id=u_optout.id, full_name="OptOut Farmer", phone="9000000003", village="Thiruvaiyaru", district="Thanjavur", is_active=True, is_demo=False)
    db.add_all([f_viewer, f_optin, f_optout])
    db.flush()

    db.execute(
        text("UPDATE farmers SET share_cultivation_nearby = 1, share_area_nearby = 0, nearby_locality_label = 'Orathanadu East' WHERE id = :id"),
        {"id": f_optin.id},
    )
    db.execute(
        text("UPDATE farmers SET share_cultivation_nearby = 0, share_area_nearby = 1 WHERE id = :id"),
        {"id": f_optout.id},
    )

    fm_optin = Farm(farmer_id=f_optin.id, farm_name="Secret Farm Name", village="Orathanadu", district="Thanjavur", total_area_acres=3.5, latitude=10.628, longitude=79.259)
    fm_optout = Farm(farmer_id=f_optout.id, farm_name="Hidden Farm", village="Thiruvaiyaru", district="Thanjavur", total_area_acres=2.0, latitude=10.880, longitude=79.104)
    db.add_all([fm_optin, fm_optout])
    db.flush()

    c_optin = Crop(farm_id=fm_optin.id, farmer_id=f_optin.id, crop_name="Paddy", variety="ADT-45", area_acres=2.5, crop_stage="Flowering", expected_harvest_date=None, status="active", is_demo=False)
    c_optout = Crop(farm_id=fm_optout.id, farmer_id=f_optout.id, crop_name="Sugarcane", variety="Co-86032", area_acres=1.8, crop_stage="Vegetative", expected_harvest_date="2026-12-20", status="active", is_demo=False)
    db.add_all([c_optin, c_optout])
    db.commit()
    ids = {
        "viewer_token": create_access_token(user_id=u_viewer.id, role="farmer"),
        "optin_token": create_access_token(user_id=u_optin.id, role="farmer"),
        "buyer_token": create_access_token(user_id=u_buyer.id, role="buyer"),
        "optin_farmer_id": f_optin.id,
        "optout_farmer_id": f_optout.id,
        "optin_crop_id": c_optin.id,
        "optout_crop_id": c_optout.id,
    }
    db.close()
    return ids


def test_nearby_crops_opt_in_privacy_and_revocation():
    _, SessionMaker = _make_isolated_db(with_consent_cols=True)
    ids = _seed_nearby_scenario(SessionMaker)

    def override_db():
        db = SessionMaker()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            # 1. Unauthorized requests rejected
            assert client.get("/api/nearby-crops").status_code == 401
            assert client.get("/api/nearby-crops", headers={"Authorization": f"Bearer {ids['buyer_token']}"}).status_code == 403

            # 2. Only opted-in farmer appears; opted-out excluded; private fields omitted
            res = client.get(
                "/api/nearby-crops?lat=10.600&lng=79.250",
                headers={"Authorization": f"Bearer {ids['viewer_token']}"},
            )
            assert res.status_code == 200, res.text
            body = res.json()
            assert body["total"] == 1
            item = body["items"][0]
            assert item["crop_name"] == "Paddy"
            assert item["locality"] == "Orathanadu East"
            assert item["distance_km"] is not None and item["distance_km"] > 0
            assert item["expected_harvest_date"] is None
            assert item["approximate_area_acres"] is None  # share_area_nearby is False
            for forbidden in ("phone", "latitude", "longitude", "farm_name", "user_id", "farmer_code"):
                assert forbidden not in item

            # 3. Opted-out crop detail returns 404
            assert (
                client.get(
                    f"/api/nearby-crops/{ids['optout_crop_id']}",
                    headers={"Authorization": f"Bearer {ids['viewer_token']}"},
                ).status_code
                == 404
            )

            # 4. Cross-farmer sharing update blocked with 403
            assert (
                client.put(
                    f"/api/farmers/{ids['optin_farmer_id']}/nearby-sharing",
                    headers={"Authorization": f"Bearer {ids['viewer_token']}"},
                    json={"share_cultivation_nearby": False},
                ).status_code
                == 403
            )

            # 5. Farmer enables area sharing, then revokes sharing completely
            upd = client.put(
                f"/api/farmers/{ids['optin_farmer_id']}/nearby-sharing",
                headers={"Authorization": f"Bearer {ids['optin_token']}"},
                json={"share_cultivation_nearby": True, "share_area_nearby": True, "nearby_locality_label": "Orathanadu"},
            )
            assert upd.status_code == 200
            res2 = client.get("/api/nearby-crops", headers={"Authorization": f"Bearer {ids['viewer_token']}"})
            assert res2.json()["items"][0]["approximate_area_acres"] == 2.5
            assert res2.json()["items"][0]["distance_km"] is None  # Missing viewer coords -> village/district fallback

            rev = client.put(
                f"/api/farmers/{ids['optin_farmer_id']}/nearby-sharing",
                headers={"Authorization": f"Bearer {ids['optin_token']}"},
                json={"share_cultivation_nearby": False, "share_area_nearby": True},
            )
            assert rev.status_code == 200
            assert rev.json()["share_cultivation_nearby"] is False
            assert rev.json()["share_area_nearby"] is False

            res3 = client.get("/api/nearby-crops", headers={"Authorization": f"Bearer {ids['viewer_token']}"})
            assert res3.json()["total"] == 0
    finally:
        app.dependency_overrides.clear()


def test_nearby_crops_fails_closed_when_consent_schema_absent():
    _, SessionMaker = _make_isolated_db(with_consent_cols=False)
    db = SessionMaker()
    u = User(username="f_nocols", phone="9000000010", password_hash=hash_password("p"), role="farmer", full_name="Farmer", is_active=True)
    db.add(u)
    db.flush()
    f = Farmer(user_id=u.id, full_name="Farmer", phone="9000000010", village="Pattukkottai", district="Thanjavur", is_active=True)
    db.add(f)
    db.commit()
    token = create_access_token(user_id=u.id, role="farmer")
    db.close()

    def override_db():
        s = SessionMaker()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            res = client.get("/api/nearby-crops", headers={"Authorization": f"Bearer {token}"})
            assert res.status_code == 200
            assert res.json()["sharing_schema_ready"] is False
            assert res.json()["items"] == []
    finally:
        app.dependency_overrides.clear()


def test_coordinate_validation_rejects_invalid_and_null_island():
    assert is_valid_coordinate_pair(10.628, 79.259) is True
    assert is_valid_coordinate_pair(None, 79.259) is False
    assert is_valid_coordinate_pair(0.0, 0.0) is False
    assert is_valid_coordinate_pair(95.0, 79.259) is False
    assert is_valid_coordinate_pair(10.628, 190.0) is False
    assert is_valid_coordinate_pair(float("nan"), 79.259) is False
