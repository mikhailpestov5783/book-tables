from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TableBase(BaseModel):
    seats: int


class TableCreate(TableBase):
    pass


class TableRead(TableBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class TableUpdate(BaseModel):
    seats: int | None = None
