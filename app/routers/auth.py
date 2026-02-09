from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from loguru import logger
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from db import get_db
from repo.user import UserRepo
from schemas.auth import TokenPair, RefreshRequest, ChangePassword
from schemas.user import UserCreate, UserRead
from utils import (
    get_password_hash,
    verify_password,
    create_tokens,
    decode_token,
    authenticate_user
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
        "/register",
        status_code=201,
        response_model=UserRead,
        summary="Регистрация пользователя",
)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    """
Регистрация пользователя

Принимает JSON со следующими полями:
- email: валидная электронная почта. Используется в качестве логина (string)
- password: пароль пользователя (string)
- phone: Номер телефона пользователя (string, необязательное поле)
- full_name: Полное имя пользователя (string, необязательное поле)
"""
    repo = UserRepo(db)
    try:
        user = await repo.create(
            email=user_in.email,
            password=get_password_hash(user_in.password),
            phone_number=user_in.phone_number,
            full_name=user_in.full_name,
        )
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Email already registered")
    except Exception as e:
        logger.exception("User creation failed")
        raise HTTPException(status_code=500, detail=str(e))
    return user


@router.post(
        "/login",
        response_model=TokenPair,
        summary="Аутентификация пользователя"
)
async def login(form_data: OAuth2PasswordRequestForm = Depends(),
                db: AsyncSession = Depends(get_db)):
    """
Аутентификация пользователя

Принимает данные формы с полями:
- username: электронная почта пользователя (string)
- password: пароль пользователя (string)
"""
    repo = UserRepo(db)
    user = await repo.get_by_email(form_data.username)
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(status_code=401, detail="Incorrect credentials",
                            headers={"WWW-Authenticate": "Bearer"})
    tokens = create_tokens(str(user.id))
    return tokens


@router.post(
        "/refresh",
        response_model=TokenPair,
        summary="Обновление токенов"
)
async def refresh_token(refresh_token: RefreshRequest):
    """
Обновление токенов

Принимает JSON со следующим полем:
- refresh_token: действующий refresh токен (string)
"""
    try:
        payload = decode_token(refresh_token.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type",
                                headers={"WWW-Authenticate": "Bearer"})
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=401, detail="Invalid token payload",
                headers={"WWW-Authenticate": "Bearer"})
    except Exception:
        raise HTTPException(
            status_code=401, detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"})

    tokens = create_tokens(user_id)
    return tokens


@router.post(
        "/change-password",
        summary="Смена пароля пользователя"
)
async def change_password(
    change_pass: ChangePassword,
    current_user: dict = Depends(authenticate_user),
    db: AsyncSession = Depends(get_db)
):
    """
Смена пароля пользователя

Принимает JSON со следующими полями:
- old_password: текущий пароль пользователя (string)
- new_password: новый пароль пользователя (string)

Доступно авторизованным пользователям
"""
    repo = UserRepo(db)
    user = await repo.get_by_id(int(current_user.get("sub")))
    if not user or not verify_password(
        change_pass.old_password, user.password
    ):
        raise HTTPException(
            status_code=401, detail="Incorrect credentials",
            headers={"WWW-Authenticate": "Bearer"})
    user = await repo.update(
        user.id, password=get_password_hash(change_pass.new_password))
    return {"status": "password changed"}
