import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert "DocMind" in response.json()["message"]


def test_unauthorized_case_access():
    """Accessing /cases without a token should return 401."""
    response = client.get("/cases")
    assert response.status_code == 401


def test_signup_and_login():
    """Full signup → login flow should work and return a token."""
    # Signup
    signup_res = client.post("/auth/signup", json={"username": "testuser_api", "password": "testpass123"})
    assert signup_res.status_code == 201

    # Login
    login_res = client.post("/auth/login", json={"username": "testuser_api", "password": "testpass123"})
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()


def test_duplicate_signup_rejected():
    """Signing up with the same username twice should fail."""
    client.post("/auth/signup", json={"username": "dupuser", "password": "pass"})
    dup_res = client.post("/auth/signup", json={"username": "dupuser", "password": "pass"})
    assert dup_res.status_code == 400


def test_wrong_password_login():
    """Login with wrong password should return 401, not crash."""
    client.post("/auth/signup", json={"username": "wrongpw_user", "password": "correct"})
    res = client.post("/auth/login", json={"username": "wrongpw_user", "password": "incorrect"})
    assert res.status_code == 401


def test_case_crud_with_auth():
    """Authenticated user should be able to create and list cases."""
    client.post("/auth/signup", json={"username": "caseuser", "password": "pass"})
    login_res = client.post("/auth/login", json={"username": "caseuser", "password": "pass"})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create case
    create_res = client.post("/cases", json={"title": "Test Case"}, headers=headers)
    assert create_res.status_code == 201

    # List cases
    list_res = client.get("/cases", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1
