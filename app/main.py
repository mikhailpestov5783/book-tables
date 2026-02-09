from fastapi import FastAPI
from loguru import logger
from starlette.middleware.cors import CORSMiddleware

from logger_config import log_config
from routers import auth, table, booking

log_config()

app = FastAPI(
    title='Table Booking API',
    summary='Сервис бронирования столов в ресторане',
    description="""
Сервис бронирования столов в ресторане


Доступные действия:
- Регистрация и аутентификация пользователей
- Просмотр доступных для бронирования столов с учётом времени и вместимости
- Бронирование стола на определённое время
- Просмотр, изменение и отмена своих бронирований
- Администрирование столов (для пользователей с повышенным уровнем доступа)
""",
    version="0.1.0"
)

app.include_router(auth.router)
app.include_router(booking.router)
app.include_router(table.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
logger.info("App started")
