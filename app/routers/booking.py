from datetime import datetime, timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db import get_db
from repo.booking import BookingRepo
from repo.user import UserRepo
from schemas.booking import BookingCreate, BookingRead, BookingUpdate
from tasks import send_mail
from utils import authenticate_user, check_schedule


router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post(
    "/",
    summary="Бронирование стола",
    status_code=201,
    response_model=BookingRead
)
async def book_table(
    new_booking: BookingCreate,
    token_payload: dict = Depends(authenticate_user),
    db: AsyncSession = Depends(get_db)
):
    """
Бронирование стола
Проверяет валидность переданного времени,
пересечение с уже забронированным временем данного пользователя,
существующее бронирование данного стола

Принимает JSON со следующими полями:
- dt: Время начала бронирования (datetime)
- table_id: Идентификатор стола (integer)

Доступно авторизованным пользователям
"""
    new_booking.dt = new_booking.dt.replace(tzinfo=settings.TZ)
    if not check_schedule(
        new_booking.dt,
        new_booking.dt + timedelta(hours=settings.BOOK_DURATION)
    ):
        raise HTTPException(status_code=400, detail="Unavailable time")
    user_id = int(token_payload['sub'])
    repo = BookingRepo(db)
    overlap = await repo.get_overlapping(
        new_booking.dt,
        new_booking.dt + timedelta(hours=settings.BOOK_DURATION),
        user_id=user_id
    )
    if len(overlap) > 0:
        raise HTTPException(status_code=400, detail="Booking overlapping")
    overlap = await repo.get_overlapping(
        new_booking.dt,
        new_booking.dt + timedelta(hours=settings.BOOK_DURATION),
        table_id=new_booking.table_id
    )
    if len(overlap) > 0:
        raise HTTPException(status_code=400, detail="Table already booked")
    try:
        db_booking = await repo.create(
            start=new_booking.dt,
            end=new_booking.dt + timedelta(hours=settings.BOOK_DURATION),
            user_id=user_id,
            table_id=new_booking.table_id
        )
        user_repo = UserRepo(db)
        db_user = await user_repo.get_by_id(user_id)
        send_mail.delay(
            db_user.email, 'Информация о бронировании',
            f'Уведомляем вас, что вы забронировали стол №{new_booking.table_id} в нашем ресторане.'  # noqa
            f'Время бронирования с {new_booking.dt} по {new_booking.dt + timedelta(hours=settings.BOOK_DURATION)}')  # noqa
    except Exception as e:
        logger.exception("Booking creation failed")
        raise HTTPException(status_code=500, detail=str(e))
    logger.info(f"Booking #{db_booking.id} created")
    return db_booking


@router.get(
    "/my",
    summary="Получение списка бронирований пользователя",
    response_model=List[BookingRead]
)
async def get_user_bookings(
    token_payload: dict = Depends(authenticate_user),
    db: AsyncSession = Depends(get_db)
):
    """
Получение списка бронирований пользователя, исключая прошедшие

Доступно авторизованным пользователям
"""
    repo = BookingRepo(db)
    user_id = int(token_payload['sub'])
    bookings = await repo.get_list(
        date_gt=datetime.now(settings.TZ),
        user_id=user_id)
    return bookings


@router.patch(
    "/{booking_id}",
    summary="Обновление бронирования",
    response_model=BookingRead,
)
async def update_booking(
    booking_id: int,
    new_booking: BookingUpdate,
    token_payload: dict = Depends(authenticate_user),
    db: AsyncSession = Depends(get_db)
):
    """
Обновление бронирования
Проверяет валидность переданного времени,
пересечение с уже забронированным временем данного пользователя,
существующее бронирование данного стола

Принимает параметр адреса:
- booking_id: Идентификатор бронирования

Принимает JSON со следующими полями:
- table_id: Идентификатор стола (integer)
- dt: Время начала бронирования (datetime)

Доступно авторизованным пользователям
"""
    user_id = int(token_payload['sub'])
    repo = BookingRepo(db)
    cur_booking = await repo.get_by_id(booking_id)
    if not cur_booking:
        raise HTTPException(status_code=404, detail='Booking not found')
    if cur_booking.user_id != user_id:
        logger.warning(f"User {user_id} trying to access "
                       f"other's person booking {booking_id}")
        raise HTTPException(status_code=403, detail='Forbidden')
    dt = cur_booking.start
    table_id = cur_booking.table_id
    if new_booking.dt:
        dt = new_booking.dt.replace(tzinfo=settings.TZ)
    if new_booking.table_id:
        table_id = new_booking.table_id

    if not check_schedule(dt, dt + timedelta(hours=settings.BOOK_DURATION)):
        raise HTTPException(status_code=400, detail="Unavailable time")

    overlap = await repo.get_overlapping(
        dt, dt + timedelta(hours=settings.BOOK_DURATION),
        user_id=user_id, exclude_id=booking_id
    )
    if len(overlap) > 0:
        raise HTTPException(status_code=400, detail="Booking overlapping")

    existing = await repo.get_overlapping(
        dt, dt + timedelta(hours=settings.BOOK_DURATION),
        table_id=table_id,
        exclude_id=booking_id,
    )
    if len(existing) > 0:
        raise HTTPException(status_code=400, detail="Table already booked")
    repo = BookingRepo(db)

    try:
        db_booking = await repo.update(
            booking_id,
            start=dt,
            end=dt + timedelta(hours=settings.BOOK_DURATION),
            table_id=table_id
        )
    except Exception as e:
        logger.exception("Booking updating failed")
        raise HTTPException(status_code=500, detail=str(e))
    return db_booking


@router.delete(
    "/{booking_id}",
    summary="Удаление бронирования",
)
async def delete_booking(
    booking_id: int,
    token_payload: dict = Depends(authenticate_user),
    db: AsyncSession = Depends(get_db)
):
    """
Удаление бронирования
Не позволяет удалять бронирование в пределах ближайшего времени

Принимает параметр адреса:
- table_id: Идентификатор бронирования

Доступно авторизованным пользователям
"""
    user_id = int(token_payload['sub'])
    repo = BookingRepo(db)
    cur_booking = await repo.get_by_id(booking_id)
    if not cur_booking:
        raise HTTPException(status_code=404, detail='Booking not found')
    if cur_booking.user_id != user_id:
        logger.warning(f"User {user_id} trying to access "
                       f"other's person booking {booking_id}")
        raise HTTPException(status_code=403, detail='Forbidden')
    if cur_booking.start - datetime.now(settings.TZ) < timedelta(hours=1):
        raise HTTPException(status_code=400,
                            detail="Cancellation already impossible")
    try:
        await repo.delete(booking_id)
    except Exception as e:
        logger.exception("Booking deletion failed")
        raise HTTPException(status_code=500, detail=str(e))
    return {'status': 'deleted'}
