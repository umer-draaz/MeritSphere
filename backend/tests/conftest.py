"""API tests need a TEST database (never your real one). Set TEST_DATABASE_URL, for example:
   TEST_DATABASE_URL=postgresql+psycopg://postgres:PASSWORD@localhost:5432/meritsphere_test
Engine tests (test_engine.py) need no database at all."""
import os
import uuid

import pytest

TEST_URL = os.environ.get("TEST_DATABASE_URL")
if TEST_URL:
    os.environ["DATABASE_URL"] = TEST_URL


@pytest.fixture(scope="session")
def client():
    if not TEST_URL:
        pytest.skip("Set TEST_DATABASE_URL to run the API tests")
    from fastapi.testclient import TestClient

    from app.database import SessionLocal
    from app.main import app
    from app.seed import seed_admin, seed_demo

    with SessionLocal() as db:
        seed_demo(db)
        seed_admin(db, "admin@test.com", "Admin12345")
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def admin_headers(client):
    r = client.post("/api/v1/auth/login", json={"email": "admin@test.com", "password": "Admin12345"})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture()
def student(client):
    """A fresh registered student for each test."""
    email = f"student-{uuid.uuid4().hex[:8]}@test.com"
    r = client.post("/api/v1/auth/register", json={"full_name": "Test Student", "email": email,
                                                   "password": "Password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture(scope="session")
def offering_ids(client):
    """Ids of the demo offerings by program name."""
    rows = client.get("/api/v1/offerings", params={"q": "(DEMO)", "limit": 100}).json()
    return {r["program_name"]: r["offering_id"] for r in rows}
