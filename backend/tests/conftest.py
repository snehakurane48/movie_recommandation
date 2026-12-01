import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure project root is on PYTHONPATH for imports
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(PROJECT_ROOT))

from backend.app.main import app as base_app
from backend.app.db import init_db, SessionLocal
from backend.app.models import User
from backend.app.core.security import get_password_hash

# Ensure tables and seed movies exist for the test session
init_db()


@pytest.fixture(scope="session")
def client():
    """Provides a TestClient for the entire session."""
    with TestClient(base_app) as c:
        yield c


def _ensure_user(email: str, password: str, display_name: str) -> dict:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                email=email,
                hashed_password=get_password_hash(password),
                display_name=display_name,
            )
            db.add(user)
            db.commit()
        else:
            user.hashed_password = get_password_hash(password)
            db.commit()
    finally:
        db.close()
    return {"email": email, "password": password}


@pytest.fixture(scope="session")
def test_user():
    return _ensure_user("test@example.com", "Secret123!", "Test User")


@pytest.fixture(scope="session")
def test_user2():
    return _ensure_user("test2@example.com", "Secret123!", "Second User")


@pytest.fixture(scope="session")
def auth_header(client: TestClient, test_user: dict):
    response = client.post("/api/v1/auth/login", json=test_user)
    assert response.status_code == 200, "Login failed in fixture"
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def auth_header_user2(client: TestClient, test_user2: dict):
    response = client.post("/api/v1/auth/login", json=test_user2)
    assert response.status_code == 200, "User2 login failed in fixture"
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
