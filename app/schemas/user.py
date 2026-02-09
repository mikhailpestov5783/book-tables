from datetime import datetime

from pydantic import BaseModel, EmailStr, ConfigDict


class UserBase(BaseModel):
    email: EmailStr
    phone_number: str | None = None
    full_name: str | None = None


class UserCreate(UserBase):
    password: str


class UserRead(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str = "user"
    created_at: datetime | None = None
    updated_at: datetime | None = None


class UserUpdate(BaseModel):
    phone_number: str | None = None
    full_name: str | None = None
    email: EmailStr | None = None
