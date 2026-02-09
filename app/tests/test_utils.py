from datetime import datetime, timedelta

from fastapi import HTTPException
import pytest

import utils
from config import settings
from constants import Roles


def test_verify_password():
    password = "test"
    pass_hash = utils.get_password_hash(password)
    assert utils.verify_password(password, pass_hash)


def test_create_tokens():
    token_pair = utils.create_tokens("test")
    access_token = token_pair["access_token"]
    refresh_token = token_pair["refresh_token"]
    assert token_pair["token_type"] == "bearer"

    access_payload = utils.decode_token(access_token)
    assert access_payload["sub"] == "test"
    assert access_payload["type"] == "access"
    stamp = datetime.now(settings.TZ) + \
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    assert access_payload["exp"] <= stamp.timestamp()

    refresh_payload = utils.decode_token(refresh_token)
    assert refresh_payload["sub"] == "test"
    assert refresh_payload["type"] == "refresh"
    stamp = datetime.now(settings.TZ) + \
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    assert refresh_payload["exp"] <= stamp.timestamp()


def test_invalid_token():
    assert utils.decode_token("") == {}


def test_check_schedule(booking_time):
    start = booking_time
    end = start + timedelta(hours=settings.BOOK_DURATION)
    assert utils.check_schedule(start, end)

    start = start.replace(hour=(settings.OPENING_TIME - 1) % 24)
    assert not utils.check_schedule(start, end)

    end = end.replace(hour=(settings.CLOSING_TIME + 1) % 24)
    start = end - timedelta(hours=settings.BOOK_DURATION)
    assert not utils.check_schedule(start, end)


@pytest.mark.asyncio
async def test_check_role(db_session, test_user_factory):
    user = await test_user_factory(role=Roles.ADMIN)

    await utils.check_user_role(
        user_id=user.id,
        required_roles=[Roles.ADMIN],
        db_session=db_session,
    )


@pytest.mark.asyncio
async def test_check_role_forbidden(db_session, test_user_factory):
    user = await test_user_factory(role=Roles.USER)

    with pytest.raises(HTTPException) as exc:
        await utils.check_user_role(
            user_id=user.id,
            required_roles=[Roles.ADMIN],
            db_session=db_session,
        )

        assert exc.value.status_code == 403
