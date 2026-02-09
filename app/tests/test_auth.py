import pytest

from utils import create_tokens


@pytest.mark.asyncio
async def test_register_login(client):
    data = {
        "email": "test@test.com",
        "password": "test"
    }
    response = await client.post("/auth/register", json=data)
    assert response.status_code == 201
    res = response.json()
    assert res["email"] == "test@test.com"
    assert "password" not in res

    data = {
        "username": "test@test.com",
        "password": "test"
    }
    response = await client.post('auth/login', data=data)
    assert response.status_code == 200
    res = response.json()
    assert "access_token" in res
    assert "refresh_token" in res


@pytest.mark.asyncio
async def test_change_password(client):
    data = {
        "email": "test@test.com",
        "password": "test"
    }
    await client.post("/auth/register", json=data)

    data = {
        "username": "test@test.com",
        "password": "test"
    }
    response = await client.post('auth/login', data=data)
    token = response.json()["access_token"]

    data = {
        "old_password": "test",
        "new_password": "new",
    }
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.post("/auth/change-password",
                                 json=data, headers=headers)
    assert response.status_code == 200

    data = {
        "username": "test@test.com",
        "password": "test"
    }
    response = await client.post('auth/login', data=data)
    assert response.status_code == 401

    data["password"] = "new"
    response = await client.post('auth/login', data=data)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_refresh_token(client, test_user_factory):
    user = await test_user_factory()
    refresh = create_tokens(str(user.id))["refresh_token"]

    data = {"refresh_token": refresh}
    response = await client.post('auth/refresh', json=data)
    assert response.status_code == 200
    res = response.json()
    assert "access_token" in res
    assert refresh != res["refresh_token"]
