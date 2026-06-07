import time
from datetime import datetime, timedelta, timezone

import jwt
import pytest


@pytest.mark.asyncio
async def test_register(client):
    response = await client.post(
        "/auth/register",
        json={"email": "newuser@example.com", "password": "securepassword123"},
    )
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_register_duplicate_email(client, test_user):
    response = await client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "anotherpassword123"},
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_register_short_password(client):
    response = await client.post(
        "/auth/register",
        json={"email": "short@example.com", "password": "short"},
    )
    assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
async def test_login(client, test_user):
    response = await client.post(
        "/auth/login",
        json={"email": "test@example.com", "password": "testpassword123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_invalid_password(client, test_user):
    response = await client.post(
        "/auth/login",
        json={"email": "test@example.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(client):
    response = await client.post(
        "/auth/login",
        json={"email": "nobody@example.com", "password": "somepassword"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_protected_route_with_token(client, auth_token):
    response = await client.get(
        "/crawl",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_protected_route_without_token(client):
    response = await client.get("/crawl")
    assert response.status_code in (401, 403)


@pytest.mark.asyncio
async def test_invalid_token(client):
    response = await client.get(
        "/crawl",
        headers={"Authorization": "Bearer invalid-token-here"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_expired_token(client, test_user):
    # Create an expired token
    payload = {
        "sub": test_user.id,
        "exp": datetime.now(timezone.utc) - timedelta(hours=1),
        "iat": datetime.now(timezone.utc) - timedelta(hours=25),
    }
    expired_token = jwt.encode(payload, "test-secret-key", algorithm="HS256")

    response = await client.get(
        "/crawl",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert response.status_code == 401
