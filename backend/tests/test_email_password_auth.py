"""Tests for Email + Password Registration, Login, Protected Endpoints, and Logout."""
from fastapi.testclient import TestClient

from app.database.session import SessionLocal
from app.main import app
from app.models.entities import User


def test_email_registration_login_protected_and_logout():
    with TestClient(app) as client:
        # 1. Invalid email rejected
        bad_email = client.post(
            "/api/auth/register",
            json={"full_name": "Kaveri Farmer", "email": "not-an-email", "password": "secret123"},
        )
        assert bad_email.status_code == 422

        # 2. Valid registration succeeds and hashes password
        reg = client.post(
            "/api/auth/register",
            json={"full_name": "Kaveri Farmer", "email": "Kaveri.Test@Example.com", "password": "secret123"},
        )
        assert reg.status_code == 201, reg.text
        reg_data = reg.json()
        assert reg_data["access_token"]
        assert reg_data["auth_mode"] == "password_auth"
        assert reg_data["user"]["email"] == "kaveri.test@example.com"
        assert reg_data["user"]["role"] == "farmer"
        assert "password_hash" not in reg_data["user"]

        db = SessionLocal()
        try:
            saved_user = db.query(User).filter(User.email == "kaveri.test@example.com").first()
            assert saved_user is not None
            assert saved_user.password_hash.startswith("pbkdf2_sha256$")
            assert "secret123" not in saved_user.password_hash
        finally:
            db.close()

        # 3. Duplicate email (case-insensitive) rejected
        dup = client.post(
            "/api/auth/register",
            json={"full_name": "Duplicate", "email": "kaveri.test@example.com", "password": "secret123"},
        )
        assert dup.status_code == 409

        # 4. Login: wrong password & unknown email rejected
        bad_pw = client.post(
            "/api/auth/login",
            json={"email": "kaveri.test@example.com", "password": "wrongpassword"},
        )
        assert bad_pw.status_code == 401

        unknown = client.post(
            "/api/auth/login",
            json={"email": "nobody@example.com", "password": "secret123"},
        )
        assert unknown.status_code == 401

        # 5. Correct email & password login succeeds
        login_res = client.post(
            "/api/auth/login",
            json={"email": "KAVERI.TEST@example.com", "password": "secret123"},
        )
        assert login_res.status_code == 200, login_res.text
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 6. Unauthenticated protected requests rejected
        assert client.get("/api/auth/me").status_code == 401
        assert client.get("/api/farmers").status_code == 401

        # 7. Authenticated requests succeed & cannot access other farmer's private record
        me_res = client.get("/api/auth/me", headers=headers)
        assert me_res.status_code == 200
        assert me_res.json()["email"] == "kaveri.test@example.com"
        assert client.get("/api/farmers", headers=headers).status_code == 200
        assert client.get("/api/farmers/1", headers=headers).status_code == 403

        # 8. Logout revokes token; previously valid token is rejected afterwards
        logout_res = client.post("/api/auth/logout", headers=headers)
        assert logout_res.status_code == 200
        assert client.get("/api/auth/me", headers=headers).status_code == 401
        assert client.get("/api/farmers", headers=headers).status_code == 401
