from datetime import datetime
from typing import Sequence

from sqlalchemy import and_, delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models import Booking


class BookingRepo:
    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def get_by_id(self, booking_id: int) -> Booking | None:
        stmt = select(Booking).where(Booking.id == booking_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_list(self, date_gt: datetime = None,
                       date_lt: datetime = None, user_id: int = None,
                       table_id: int = None, skip: int = 0, limit: int = 100
                       ) -> Sequence[Booking]:
        stmt = select(Booking)
        if date_gt:
            stmt = stmt.where(Booking.start > date_gt)
        if date_lt:
            stmt = stmt.where(Booking.start < date_lt)
        if user_id:
            stmt = stmt.where(Booking.user_id == user_id)
        if table_id:
            stmt = stmt.where(Booking.table_id == table_id)
        stmt = stmt.offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_overlapping(self, start: datetime, end: datetime,
                              user_id: int = None, table_id: int = None,
                              exclude_id: int = None):
        stmt = select(Booking).where(
            or_(
                and_(Booking.start <= start, Booking.end > start),
                and_(Booking.start < end, Booking.end >= end)
            )
        )
        if user_id:
            stmt = stmt.where(Booking.user_id == user_id)
        if table_id:
            stmt = stmt.where(Booking.table_id == table_id)
        if exclude_id:
            stmt = stmt.where(Booking.id != exclude_id)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def create(self, start: datetime, end: datetime,
                     user_id: int, table_id: int) -> Booking:
        try:
            booking = Booking(start=start, end=end,
                              user_id=user_id, table_id=table_id)
            self.db.add(booking)
            await self.db.commit()
            await self.db.refresh(booking)
            return booking
        except Exception:
            await self.db.rollback()
            raise

    async def update(self, booking_id: int, **kwargs) -> Booking | None:
        try:
            stmt = update(Booking).where(
                Booking.id == booking_id
            ).values(**kwargs).returning(Booking)
            result = await self.db.execute(stmt)
            await self.db.commit()
            return result.scalar_one_or_none()
        except Exception:
            await self.db.rollback()
            raise

    async def delete(self, booking_id: int):
        stmt = delete(Booking).where(Booking.id == booking_id)
        try:
            await self.db.execute(stmt)
            await self.db.commit()
        except Exception:
            await self.db.rollback()
            raise
