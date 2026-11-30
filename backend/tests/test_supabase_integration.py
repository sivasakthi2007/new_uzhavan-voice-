"""Tests for Supabase integration: configuration flags, Auth token exchange, schema status, and SQL migrations."""
import re
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.supabase_client import SupabaseUserClaims, normalize_supabase_role
from app.main import app


REPO_ROOT = Path(__file__).resolve().parents[2]
SUPABASE_MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"


def test_supabase_settings_flags():
    unconfigured = Settings(
        SUPABASE_URL="",
        SUPABASE_PUBLISHABLE_KEY="",
        SUPABASE_SECRET_KEY="",
        DATABASE_URL="sqlite:///./data/test.db",
    )
    assert unconfigured.is_supabase_configured is False
    assert unconfigured.is_postgres_configured is False

    configured = Settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_PUBLISHABLE_KEY="sb_publishable_demo",
        SUPABASE_SECRET_KEY="",
        DATABASE_URL="postgresql+psycopg://postgres:pass@db.example.supabase.co:5432/postgres?sslmode=require",
    )
    assert configured.is_supabase_configured is True
    assert configured.is_postgres_configured is True


def test_normalize_supabase_role():
    assert normalize_supabase_role("farmer") == "farmer"
    assert normalize_supabase_role("fpo_staff") == "fpo_staff"
    assert normalize_supabase_role("FPO") == "fpo_staff"
    assert normalize_supabase_role("agronomist") == "expert"
    assert normalize_supabase_role("driver") == "transporter"
    assert normalize_supabase_role("buyer") == "buyer"
    assert normalize_supabase_role("admin") == "admin"
    assert normalize_supabase_role("unknown") == "farmer"


def test_supabase_public_config_never_leaks_secret_key():
    fake_settings = Settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_PUBLISHABLE_KEY="sb_publishable_public_only",
        SUPABASE_SECRET_KEY="sb_secret_never_expose",
        SUPABASE_AUTH_ENABLED=True,
    )
    with patch("app.api.auth_routes.get_settings", return_value=fake_settings):
        with TestClient(app) as client:
            res = client.get("/api/auth/supabase/config")
            assert res.status_code == 200
            body = res.json()
            assert body["supabase_configured"] is True
            assert body["supabase_auth_enabled"] is True
            assert body["supabase_url"] == "https://example.supabase.co"
            assert body["supabase_publishable_key"] == "sb_publishable_public_only"
            assert body["publishable_key_configured"] is True
            assert "SUPABASE_SECRET_KEY" not in body
            assert "secret_key" not in body
            assert "sb_secret_never_expose" not in res.text


def test_supabase_status_endpoint_when_unconfigured():
    unconfigured = Settings(SUPABASE_URL="", SUPABASE_PUBLISHABLE_KEY="", SUPABASE_SECRET_KEY="")
    with patch("app.core.supabase_client.get_settings", return_value=unconfigured):
        with TestClient(app) as client:
            res = client.get("/api/supabase/status")
            assert res.status_code == 200
            data = res.json()
            assert data["configured"] is False
            assert data["tables_applied"] is False


def test_supabase_auth_exchange_creates_and_links_user():
    fake_settings = Settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_PUBLISHABLE_KEY="sb_publishable_test",
        SUPABASE_SECRET_KEY="sb_secret_test",
        SUPABASE_AUTH_ENABLED=True,
    )
    fake_claims = SupabaseUserClaims(
        supabase_uid="11111111-2222-3333-4444-555555555555",
        email="kaveri.farmer@example.com",
        phone="+919876500001",
        full_name="Kaveri Selvam",
        role="farmer",
        raw_user={"id": "11111111-2222-3333-4444-555555555555", "user_metadata": {"village": "Thiruvaiyaru", "district": "Thanjavur"}},
    )

    with (
        patch("app.api.auth_routes.get_settings", return_value=fake_settings),
        patch(
            "app.api.auth_routes.verify_supabase_access_token",
            new=AsyncMock(return_value=fake_claims),
        ),
    ):
        with TestClient(app) as client:
            res = client.post(
                "/api/auth/supabase/exchange",
                json={"access_token": "supabase_jwt_placeholder_token_12345", "preferred_language": "ta"},
            )
            assert res.status_code == 200, res.text
            payload = res.json()
            assert payload["auth_mode"] == "supabase_auth"
            assert payload["user"]["role"] == "farmer"
            assert payload["user"]["full_name"] == "Kaveri Selvam"
            assert payload["user"]["farmer_id"] is not None

            # Verify issued UZHAVAN360 JWT works against /api/auth/me
            me = client.get(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {payload['access_token']}"},
            )
            assert me.status_code == 200
            assert me.json()["email"] == "kaveri.farmer@example.com"


def test_supabase_migrations_cover_all_45_orm_tables():
    entities_text = (REPO_ROOT / "backend" / "app" / "models" / "entities.py").read_text(encoding="utf-8")
    orm_tables = set(re.findall(r'__tablename__\s*=\s*"([^"]+)"', entities_text))
    assert len(orm_tables) == 45

    migration_files = sorted(SUPABASE_MIGRATIONS_DIR.glob("*.sql"))
    assert len(migration_files) >= 5

    combined_sql = "\n".join(f.read_text(encoding="utf-8") for f in migration_files)
    created_tables = set(
        re.findall(r"CREATE TABLE IF NOT EXISTS\s+(?:public\.)?([a-zA-Z0-9_]+)", combined_sql)
    )
    missing = orm_tables - created_tables
    assert not missing, f"Tables missing from supabase/migrations: {sorted(missing)}"
    assert "ENABLE ROW LEVEL SECURITY" in combined_sql


def test_generate_farmer_code_format_and_uniqueness():
    from app.repositories.core_repos import generate_farmer_code

    samples = [generate_farmer_code() for _ in range(100)]
    assert len(set(samples)) == 100
    for code in samples:
        assert re.fullmatch(r"FRM-[0-9A-F]{32}", code)
        assert len(code) <= 40


def test_farmer_repository_postgres_insert_includes_farmer_code_and_retries_collision():
    from unittest.mock import MagicMock
    from sqlalchemy.exc import IntegrityError
    from app.models.entities import Farmer
    from app.repositories.core_repos import FarmerRepository

    mock_db = MagicMock()
    mock_db.bind.dialect.name = "postgresql"
    expected_farmer = Farmer(id=42, full_name="Test Farmer", village="Orathanadu", district="Thanjavur")
    mock_db.query.return_value.filter.return_value.first.return_value = expected_farmer

    # First insert raises unique violation on farmer_code; second succeeds
    collision = IntegrityError("INSERT", {}, Exception('duplicate key value violates unique constraint "farmers_farmer_code_key"'))
    ok_result = MagicMock()
    ok_result.scalar_one.return_value = 42
    mock_db.execute.side_effect = [collision, ok_result]

    repo = FarmerRepository(mock_db)
    farmer = Farmer(user_id=7, full_name="Test Farmer", phone="9876543210", village="Orathanadu", district="Thanjavur")
    created = repo.create(farmer, commit=False, record_sync=False)

    assert created.id == 42
    assert mock_db.execute.call_count == 2
    first_sql, first_params = mock_db.execute.call_args_list[0].args
    second_sql, second_params = mock_db.execute.call_args_list[1].args
    assert "INSERT INTO public.farmers" in str(first_sql)
    assert "farmer_code" in str(first_sql)
    assert re.fullmatch(r"FRM-[0-9A-F]{32}", first_params["farmer_code"])
    assert re.fullmatch(r"FRM-[0-9A-F]{32}", second_params["farmer_code"])
    assert first_params["farmer_code"] != second_params["farmer_code"]


def test_both_registration_paths_use_shared_farmer_repository():
    import uuid
    from app.models.entities import Farmer
    from app.repositories.core_repos import FarmerRepository

    unique_district = f"Z{uuid.uuid4().hex[:2].upper()}District"

    fake_settings = Settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_PUBLISHABLE_KEY="sb_publishable_test",
        SUPABASE_SECRET_KEY="sb_secret_test",
        SUPABASE_AUTH_ENABLED=True,
    )
    fake_claims = SupabaseUserClaims(
        supabase_uid="22222222-3333-4444-5555-666666666666",
        email="shared.repo@example.com",
        phone="+919876500099",
        full_name="Shared Repo Farmer",
        role="farmer",
        raw_user={"id": "22222222-3333-4444-5555-666666666666", "user_metadata": {"village": "Kumbakonam", "district": "Thanjavur"}},
    )

    with (
        patch("app.api.auth_routes.get_settings", return_value=fake_settings),
        patch("app.api.auth_routes.verify_supabase_access_token", new=AsyncMock(return_value=fake_claims)),
        patch.object(FarmerRepository, "create", autospec=True, wraps=FarmerRepository.create) as spy_create,
    ):
        with TestClient(app) as client:
            res_sb = client.post(
                "/api/auth/supabase/exchange",
                json={"access_token": "supabase_jwt_placeholder_token_99999", "preferred_language": "ta"},
            )
            assert res_sb.status_code == 200, res_sb.text
            assert spy_create.call_count == 1

            res_reg = client.post(
                "/api/farmers",
                json={
                    "full_name": "Normal Reg Farmer",
                    "phone": "9842099988",
                    "village": "Pattukkottai",
                    "district": unique_district,
                },
            )
            assert res_reg.status_code == 201, res_reg.text
            assert spy_create.call_count == 2


def test_post_email_confirmation_farmer_profile_completion_no_duplicate_user():
    from app.database.session import SessionLocal
    from app.models.entities import Farmer, User

    fake_settings = Settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_PUBLISHABLE_KEY="sb_publishable_test",
        SUPABASE_SECRET_KEY="sb_secret_test",
        SUPABASE_AUTH_ENABLED=True,
    )
    # Email-only Supabase user (no phone in auth.users) -> farmer_id is None after exchange
    fake_claims = SupabaseUserClaims(
        supabase_uid="33333333-4444-5555-6666-777777777777",
        email="confirmed.farmer@example.com",
        phone=None,
        full_name="Confirmed Farmer",
        role="farmer",
        raw_user={"id": "33333333-4444-5555-6666-777777777777", "user_metadata": {}},
    )

    with (
        patch("app.api.auth_routes.get_settings", return_value=fake_settings),
        patch("app.api.auth_routes.verify_supabase_access_token", new=AsyncMock(return_value=fake_claims)),
    ):
        with TestClient(app) as client:
            ex = client.post(
                "/api/auth/supabase/exchange",
                json={"access_token": "supabase_confirmed_jwt_123456", "preferred_language": "en"},
            )
            assert ex.status_code == 200, ex.text
            ex_body = ex.json()
            assert ex_body["user"]["role"] == "farmer"
            assert ex_body["user"]["farmer_id"] is None
            user_id = ex_body["user"]["id"]
            token = ex_body["access_token"]

            db = SessionLocal()
            users_before = db.query(User).count()
            db.close()

            # Complete Farmer profile using authenticated token
            comp = client.post(
                "/api/farmers",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "full_name": "Confirmed Farmer",
                    "phone": "9842077766",
                    "village": "Thiruvidaimarudur",
                    "district": "Thanjavur",
                },
            )
            assert comp.status_code == 201, comp.text
            assert comp.json()["access_token"] is None
            assert comp.json()["farmer"]["user_id"] == user_id

            db = SessionLocal()
            assert db.query(User).count() == users_before
            assert db.query(Farmer).filter(Farmer.user_id == user_id).count() == 1
            db.close()

            # Second attempt must not create duplicate Farmer profile
            dup = client.post(
                "/api/farmers",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "full_name": "Confirmed Farmer",
                    "phone": "9842077767",
                    "village": "Thiruvidaimarudur",
                    "district": "Thanjavur",
                },
            )
            assert dup.status_code == 400


@pytest.mark.parametrize("disallowed_role", ["buyer", "transporter", "expert"])
def test_create_farmer_rejects_buyer_transporter_expert_with_403(disallowed_role):
    from app.core.security import create_access_token, hash_password
    from app.database.session import SessionLocal
    from app.models.entities import Farmer, User

    db = SessionLocal()
    user = User(
        username=f"test_{disallowed_role}_role_guard",
        phone=f"99000000{len(disallowed_role)}",
        password_hash=hash_password("pass1234"),
        role=disallowed_role,
        full_name=f"Test {disallowed_role}",
        is_active=True,
        is_demo=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user_id=user.id, role=user.role, is_demo_session=False)
    farmers_before = db.query(Farmer).count()
    db.close()

    with TestClient(app) as client:
        res = client.post(
            "/api/farmers",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "full_name": "Unauthorized Farmer Attempt",
                "phone": f"98111111{len(disallowed_role)}",
                "village": "Orathanadu",
                "district": "Thanjavur",
            },
        )
        assert res.status_code == 403, res.text

    db = SessionLocal()
    assert db.query(Farmer).count() == farmers_before
    db.close()
