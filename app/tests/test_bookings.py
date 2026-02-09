from datetime import datetime, timedelta

import pytest

from config import settings


@pytest.mark.asyncio
async def test_create_booking(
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
    res = response.json()

    response = await client.get('/bookings/my')
    assert response.status_code == 200
    assert res in response.json()


@pytest.mark.asyncio
async def test_table_booked_already(
    client, booking_factory, test_user_factory, monkeypatch, test_auth
):
    other = await test_user_factory(email="test2@test.com")
    booking = await booking_factory(user_id=other.id)
    monkeypatch.setattr("tasks.send_mail.delay", lambda *args, **kwargs: None)

    data = {
        "table_id": booking.table_id,
        "dt": (booking.start + timedelta(hours=1)).isoformat()
    }
    response = await client.post("/bookings/", json=data)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_overlapping_bookings(
    client, table_factory, booking_time, monkeypatch, test_auth
):
    table1 = await table_factory()
    table2 = await table_factory()
    dt = booking_time
    monkeypatch.setattr("tasks.send_mail.delay", lambda *args, **kwargs: None)

    data = {
        "table_id": table1.id,
        "dt": dt.isoformat()
    }
    response = await client.post("/bookings/", json=data)
    assert response.status_code == 201

    data = {
        "table_id": table2.id,
        "dt": (dt + timedelta(hours=1)).isoformat()
    }
    response = await client.post("/bookings/", json=data)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_booking(
    client, booking_factory, booking_time, test_auth
):
    dt = booking_time
    user = test_auth
    booking = await booking_factory(start=dt, user_id=user.id)

    new_dt = dt + timedelta(hours=1)
    data = {
        'dt': new_dt.isoformat()
    }
    response = await client.patch(f"/bookings/{booking.id}", json=data)
    assert response.status_code == 200
    res = response.json()
    assert res['start'] == new_dt.isoformat()


@pytest.mark.asyncio
async def test_update_others_booking(
    client, booking_factory, booking_time, test_user_factory, test_auth
):
    dt = booking_time
    other = await test_user_factory(email="test2@test.com")
    booking = await booking_factory(start=dt, user_id=other.id)

    new_dt = dt + timedelta(hours=1)
    data = {
        'dt': new_dt.isoformat()
    }
    response = await client.patch(f"/bookings/{booking.id}", json=data)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_delete_booking(
    client, booking_factory, booking_time, test_auth
):
    dt = booking_time
    user = test_auth
    booking = await booking_factory(start=dt, user_id=user.id)

    response = await client.get('/bookings/my')
    for b in response.json():
        if b['id'] == booking.id:
            break
    else:
        assert False, "Booking must be in result"

    response = await client.delete(f'/bookings/{booking.id}')
    assert response.status_code == 200

    response = await client.get('/bookings/my')
    for b in response.json():
        assert b['id'] != booking.id


@pytest.mark.asyncio
async def test_delete_close_booking(
    client, booking_factory, monkeypatch, test_auth
):
    monkeypatch.setattr("utils.check_schedule", lambda x, y: True)

    dt = datetime.now(settings.TZ) + \
        (timedelta(hours=settings.BOOK_CANCEL_DELAY) / 2)
    user = test_auth
    booking = await booking_factory(start=dt, user_id=user.id)

    response = await client.get('/bookings/my')
    for b in response.json():
        if b['id'] == booking.id:
            break
    else:
        assert False, "Booking must be in result"

    response = await client.delete(f'/bookings/{booking.id}')
    assert response.status_code == 400
