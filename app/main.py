import time

from fastapi import FastAPI, Response
from loguru import logger
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest
)
from starlette.middleware.base import BaseHTTPMiddleware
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

request_count = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status_code']
)

request_duration = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)


class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        
        request_count.labels(
            method=request.method,
            endpoint=request.url.path,
            status_code=response.status_code
        ).inc()
        
        request_duration.labels(
            method=request.method,
            endpoint=request.url.path
        ).observe(process_time)
        
        return response


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


app.add_middleware(PrometheusMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
logger.info("App started")
