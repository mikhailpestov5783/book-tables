import uuid
from datetime import datetime, timedelta
from typing import Annotated

import bcrypt
import jwt
from fastapi import HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from constants import Roles
from db import get_db
from repo.user import UserRepo

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(
        bytes(password, encoding="utf-8"),
        bcrypt.gensalt(),
    ).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        bytes(plain_password, encoding="utf-8"),
        bytes(hashed_password, encoding="utf-8"),
    )


def create_tokens(user_id: str) -> dict:
    to_encode = {"sub": user_id}
    expire = datetime.now(settings.TZ) + \
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access",
                      "jti": uuid.uuid4().hex})
    access_jwt = jwt.encode(to_encode, settings.SECRET_KEY,
                            algorithm=settings.ALGORITHM)
    expire = datetime.now(settings.TZ) + \
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    refresh_jwt = jwt.encode(to_encode, settings.SECRET_KEY,
                             algorithm=settings.ALGORITHM)
    return {"access_token": access_jwt, "refresh_token": refresh_jwt,
            "token_type": "bearer"}


def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY,
                             algorithms=[settings.ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired",
                            headers={"WWW-Authenticate": "Bearer"})
    except Exception:
        return {}


def authenticate_user(token: Annotated[str, Depends(oauth2_scheme)]) -> dict:
    payload = decode_token(token)
    if not payload:
        raise HTTPException(
            status_code=401, detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"})
    return payload


def check_role(required_roles: list[Roles]):
    async def checker(
        payload: Annotated[dict, Depends(authenticate_user)],
        db_session: Annotated[AsyncSession, Depends(get_db)],
    ):
        await check_user_role(
            user_id=int(payload["sub"]),
            required_roles=required_roles,
            db_session=db_session,
        )
        return payload

    return checker


async def check_user_role(
    user_id: int,
    required_roles: list[Roles],
    db_session: AsyncSession,
):
    repo = UserRepo(db_session)
    user = await repo.get_by_id(user_id)

    if user.role not in required_roles:
        raise HTTPException(status_code=403, detail="Insufficient permissions")


def check_schedule(start: datetime, end: datetime) -> bool:
    if start.hour < settings.OPENING_TIME:
        if settings.OPENING_TIME < settings.CLOSING_TIME:
            return False
        if start.hour >= settings.CLOSING_TIME:
            return False
    if end.hour >= settings.CLOSING_TIME:
        if settings.OPENING_TIME < settings.CLOSING_TIME:
            return False
        if end.hour < settings.OPENING_TIME:
            return False
    return True
