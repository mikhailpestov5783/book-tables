from datetime import datetime

from pydantic import BaseModel, ConfigDict


class BookingBase(BaseModel):
    table_id: int


class BookingCreate(BookingBase):
    dt: datetime


class BookingRead(BookingBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    start: datetime
    end: datetime
    user_id: int
    created_at: datetime
    updated_at: datetime


class BookingUpdate(BaseModel):
    dt: datetime | None = None
    table_id: int | None = None
