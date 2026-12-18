from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from auth.dependencies import get_auth_service
from auth.sessions import get_sessions
from main import app


@pytest.fixture
def client():
    user = SimpleNamespace(
        id=12,
        username="test",
        email="test@example.com",
        created_at=datetime.now(timezone.utc),
    )
    service = AsyncMock()
    service.authenticate.return_value = user
    service.current_user.return_value = user
    service.register.return_value = user
    redis = AsyncMock()
    redis.get.return_value = None
    redis.exists.return_value = True
    app.dependency_overrides[get_auth_service] = lambda: service
    app.dependency_overrides[get_sessions] = lambda: redis
    try:
        with TestClient(app, base_url="https://testserver") as client:
            yield client
    finally:
        app.dependency_overrides.clear()


login = {"email": "test@example.com", "password": "testing"}


def test_register_returns_created_user(client):
    res = client.post("/auth/register", json=dict(login, username="test"))
    assert res.json() == {"id": 12, "username": "test", "email": "test@example.com"}


def test_cookie_and_bearer_login(client):
    res = client.post("/auth/login", json=login)
    assert res.status_code == 200
    assert "refresh_token" not in res.json()
    assert len(res.headers.get_list("set-cookie")) == 2
    for cookie in res.headers.get_list("set-cookie"):
        assert "HttpOnly" in cookie and "SameSite=strict" in cookie
    assert client.get("/auth/me").status_code == 200
    assert (
        client.get("/auth/me", headers={"Authorization": "Bearer bad"}).status_code
        == 401
    )
    client.cookies.clear()
    assert (
        client.get(
            "/auth/me",
            headers={"Authorization": "Bearer " + res.json()["access_token"]},
        ).status_code
        == 200
    )


def test_reject_cross_origin(client):
    assert (
        client.post(
            "/auth/login", json=login, headers={"Origin": "https://other.invalid"}
        ).status_code
        == 403
    )


def test_missing_session(client):
    assert client.post("/auth/refresh").status_code == 401
    assert client.get("/auth/me").status_code == 401
    assert client.post("/auth/logout").status_code == 204
