import asyncio
from datetime import datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine
)

from config import settings
from constants import Roles
from db import get_db
from main import app
from models import Booking, Table, User
from schemas.booking import BookingRead
from schemas.table import TableRead
from schemas.user import UserRead
from utils import authenticate_user, get_password_hash

engine = create_async_engine(settings.database_url(), poolclass=NullPool)


# ----- utility -----

@pytest.fixture(scope="session")
def event_loop(request):
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def db_session():
    async with engine.connect() as conn:
        transaction = await conn.begin()

        session = async_sessionmaker(
            bind=conn,
            expire_on_commit=False,
        )()

        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()


@pytest.fixture(autouse=True)
def override_get_db(db_session: AsyncSession):
    def _override():
        yield db_session

    app.dependency_overrides[get_db] = _override


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client


# ----- test data -----

@pytest.fixture
async def table_factory(db_session):
    async def create_table(**kwargs):
        table = Table(seats=kwargs.get("seats", 4))
        db_session.add(table)
        await db_session.flush()
        return TableRead.model_validate(table)
    return create_table


@pytest.fixture
def booking_time():
    dt = datetime.now(settings.TZ)
    dt += timedelta(days=1)
    dt = dt.replace(hour=settings.OPENING_TIME + 1)
    return dt


@pytest.fixture
async def test_user_factory(db_session):
    async def create_test_user(**kwargs):
        user = User(
            email=kwargs.get("email", "test@test.com"),
            password=get_password_hash("test"),
            role=kwargs.get("role", Roles.ADMIN)
        )
        db_session.add(user)
        await db_session.flush()
        return UserRead.model_validate(user)
    return create_test_user


@pytest.fixture
async def booking_factory(
    db_session, booking_time, table_factory, test_user_factory
):
    async def create_booking(**kwargs):
        dt = kwargs.get("start", booking_time)
        table_id = kwargs.get("table_id")
        if not table_id:
            table = await table_factory()
            table_id = table.id
        user_id = kwargs.get("user_id")
        if not user_id:
            user = await test_user_factory()
            user_id = user.id
        booking = Booking(
            start=dt,
            end=dt + timedelta(hours=settings.BOOK_DURATION),
            table_id=table_id,
            user_id=user_id
        )
        db_session.add(booking)
        await db_session.flush()
        return BookingRead.model_validate(booking)
    return create_booking


@pytest.fixture
async def test_auth(test_user_factory):
    user = await test_user_factory()

    def _override():
        return {"sub": user.id}

    app.dependency_overrides[authenticate_user] = _override
    return user
