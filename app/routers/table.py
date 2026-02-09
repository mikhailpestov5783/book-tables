from datetime import datetime, timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db import get_db
from repo.table import TableRepo
from schemas.table import TableCreate, TableRead, TableUpdate
from utils import authenticate_user, check_role, check_schedule


router = APIRouter(prefix="/tables", tags=["tables"])


@router.get(
    "/available",
    summary="Получение свободных столов",
    response_model=List[TableRead],
    dependencies=[Depends(authenticate_user)]
)
async def get_available_tables(
    dt: datetime, db: AsyncSession = Depends(get_db)
):
    """
Получение свободных столов на конкретный момент времени
Проверяет валидность переданного времени

Принимает параметр строки запроса:
- dt: Дата и время бронирования в формате YYYY-MM-DD HH:mm:ss

Доступно авторизованным пользователям
"""
    dt = dt.replace(tzinfo=settings.TZ)
    if not check_schedule(dt, dt + timedelta(hours=settings.BOOK_DURATION)):
        raise HTTPException(status_code=400, detail="Unavailable time")

    repo = TableRepo(db)
    tables = await repo.get_available(dt)
    return tables


@router.get(
    "/",
    summary="Получение всех столов",
    response_model=List[TableRead],
    dependencies=[Depends(check_role('admin'))]
)
async def get_all_tables(db: AsyncSession = Depends(get_db)):
    """
Получение всех столов

Доступно пользователям с ролью admin
"""
    repo = TableRepo(db)
    tables = await repo.get_list()
    return tables


@router.get(
    "/{table_id}",
    summary="Получение стола по id",
    response_model=TableRead,
    dependencies=[Depends(check_role('admin'))]
)
async def get_table_by_id(table_id: int, db: AsyncSession = Depends(get_db)):
    """
Получение стола по id

Принимает параметр адреса:
- table_id: Идентификатор стола

Доступно пользователям с ролью admin
"""
    repo = TableRepo(db)
    table = await repo.get_by_id(table_id)
    if not table:
        raise HTTPException(status_code=404, detail='Table not found')
    return table


@router.post(
    "/",
    summary="Создание стола",
    status_code=201,
    response_model=TableRead,
    dependencies=[Depends(check_role('admin'))]
)
async def create_table(
    new_table: TableCreate, db: AsyncSession = Depends(get_db)
):
    """
Создание стола

Принимает JSON со следующими полями:
- seats: Количество посадочных мест (integer)

Доступно пользователям с ролью admin
"""
    repo = TableRepo(db)
    try:
        db_table = await repo.create(seats=new_table.seats)
    except Exception as e:
        logger.exception("Table creation failed")
        raise HTTPException(status_code=500, detail=str(e))
    logger.info(f"Table #{db_table.id} created")
    return db_table


@router.patch(
    "/{table_id}",
    summary="Обновление стола",
    response_model=TableRead,
    dependencies=[Depends(check_role('admin'))]
)
async def update_table(
    table_id: int,
    new_table: TableUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
Обновление стола

Принимает параметр адреса:
- table_id: Идентификатор стола

Принимает JSON со следующими полями:
- seats: Количество посадочных мест (integer)

Доступно пользователям с ролью admin
"""
    repo = TableRepo(db)
    try:
        table = await repo.update(table_id, seats=new_table.seats)
    except Exception as e:
        logger.exception("Table updating failed")
        raise HTTPException(status_code=500, detail=str(e))
    if not table:
        raise HTTPException(status_code=404, detail='Table not found')
    return table


@router.delete(
    "/{table_id}",
    summary="Удаление стола",
    dependencies=[Depends(check_role('admin'))]
)
async def delete_table(table_id: int, db: AsyncSession = Depends(get_db)):
    """
Удаление стола

Принимает параметр адреса:
- table_id: Идентификатор стола

Доступно пользователям с ролью admin
"""
    repo = TableRepo(db)
    try:
        await repo.delete(table_id)
    except Exception as e:
        logger.exception("Table deletion failed")
        raise HTTPException(status_code=500, detail=str(e))
    return {'status': 'deleted'}
