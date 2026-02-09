from datetime import timedelta

import pytest


@pytest.mark.asyncio
async def test_create_table(client, test_auth):
    data = {
        'seats': 4
    }
    response = await client.post("/tables/", json=data)
    assert response.status_code == 201
    res = response.json()
    assert res['seats'] == 4

    table_id = res['id']
    response = await client.get(f'/tables/{table_id}')
    assert response.status_code == 200
    assert res == response.json()

    response = await client.get('/tables/')
    assert response.status_code == 200
    assert res in response.json()


@pytest.mark.asyncio
async def test_update_table(client, table_factory, test_auth):
    table = await table_factory(seats=4)

    data = {
        'seats': 3
    }
    response = await client.patch(f"/tables/{table.id}", json=data)
    assert response.status_code == 200
    res = response.json()
    assert res['seats'] == 3

    response = await client.get(f'/tables/{table.id}')
    assert response.status_code == 200
    assert res == response.json()


@pytest.mark.asyncio
async def test_delete_table(client, table_factory, test_auth):
    table = await table_factory()

    response = await client.delete(f'/tables/{table.id}')
    assert response.status_code == 200

    response = await client.get(f'/tables/{table.id}')
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_available_tables(
    client, table_factory, booking_time, monkeypatch, test_auth
):
    table = await table_factory()

    dt = booking_time
    monkeypatch.setattr("tasks.send_mail.delay", lambda *args, **kwargs: None)
    data = {
        "table_id": table.id,
        "dt": dt.isoformat()
    }
    response = await client.post("/bookings/", json=data)
    assert response.status_code == 201

    params = {"dt": dt - timedelta(minutes=30)}
    response = await client.get("/tables/available", params=params)
    assert response.status_code == 200
    for t in response.json():
        if t['id'] == table.id:
            break
    else:
        assert False, "Table should be available"

    params = {"dt": dt + timedelta(hours=1)}
    response = await client.get("/tables/available", params=params)
    assert response.status_code == 200
    for t in response.json():
        assert t['id'] != table.id
