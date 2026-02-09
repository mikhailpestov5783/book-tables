from typing import Sequence

from sqlalchemy import and_, delete, exists, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models import Table, Booking


class TableRepo:
    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def get_by_id(self, table_id: int) -> Table | None:
        stmt = select(Table).where(Table.id == table_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_list(self,
                       skip: int = 0, limit: int = 100) -> Sequence[Table]:
        stmt = select(Table).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def create(self, seats: int) -> Table:
        try:
            table = Table(seats=seats)
            self.db.add(table)
            await self.db.commit()
            await self.db.refresh(table)
            return table
        except Exception:
            await self.db.rollback()
            raise

    async def update(self, table_id: int, **kwargs) -> Table | None:
        try:
            stmt = update(Table).where(
                Table.id == table_id
            ).values(**kwargs).returning(Table)
            result = await self.db.execute(stmt)
            await self.db.commit()
            return result.scalar_one_or_none()
        except Exception:
            await self.db.rollback()
            raise

    async def delete(self, table_id: int) -> int:
        stmt = delete(Table).where(Table.id == table_id)
        try:
            await self.db.execute(stmt)
            await self.db.commit()
        except Exception:
            await self.db.rollback()
            raise

    async def get_available(self, dt) -> Sequence[Table]:
        subq = select(Booking.id).where(and_(
            Booking.table_id == Table.id,
            Booking.start <= dt,
            Booking.end > dt
        ))
        stmt = select(Table).where(~exists(subq))
        result = await self.db.execute(stmt)
        return result.scalars().all()
