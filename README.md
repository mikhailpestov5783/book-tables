# Book Tables

Приложение для бронирования столов в ресторане

## Быстрый запуск (рекомендуется)
1. В корне проекта запустить контейнеры:

```bash
docker-compose up --build
```

2. Приложение будет доступно по адресу: http://localhost:8000

Примечание: сервис `fastapi` в `docker-compose.yml` уже выполняет 
миграции базы данных `alembic upgrade head` перед запуском `uvicorn`.

## Локальный запуск (без полного контейнерного стека)
1. Запустите PostgreSQL и Redis (можно через Docker):

```bash
docker-compose up -d postgres redis
```

2. Перейдите в папку `app` и настройте виртуальное окружение:

```bash
cd app
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. Установите необходимые переменные окружения (пример `.env`):

```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=tables
DB_USER=postgres
DB_PASSWORD=postgres
SECRET_KEY=secret-key
REDIS_URL=redis://localhost:6379/0
FROM_EMAIL=restaurant@gmail.com
EMAIL_PASSWORD=password
```

4. Выполните миграции Alembic и запустите приложение:

```bash
alembic upgrade head
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## Тесты
В проекте настроены pytest тесты в директории `app/tests`. 
Для успешного прохождения тестов необходима запущенная база данных.

Запуск тестов:

```bash
cd app
pytest
```

## Схема моделей БД
Ниже — текстовое описание таблиц, полей и связей. Подробности определены в [app/models.py](app/models.py).

- **users**
  - `id` (PK, integer)
  - `email` (string, unique, not null)
  - `phone_number` (string, unique, nullable)
  - `full_name` (string, nullable)
  - `password` (string, not null)
  - `role` (string, default = `user`)
  - `created_at`, `updated_at` (timestamp with timezone)
  - Отношения: `bookings` — One-to-Many к таблице `bookings` (cascade delete-orphan)

- **tables**
  - `id` (PK, integer)
  - `seats` (integer, not null)
  - `created_at`, `updated_at` (timestamp with timezone)
  - Отношения: `bookings` — One-to-Many к таблице `bookings` (cascade delete-orphan)

- **bookings**
  - `id` (PK, integer)
  - `start` (timestamp with timezone, not null)
  - `end` (timestamp with timezone, not null)
  - `created_at`, `updated_at` (timestamp with timezone)
  - `user_id` (FK → `users.id`)
  - `table_id` (FK → `tables.id`)
  - Ограничения: `CheckConstraint(start < "end")` (имя `booking_time_check`)
  - Индекс: `ix_bookings_start_end_user_id` на (`start`, `end`, `user_id`)

Связи: `User (1) — (N) Booking` и `Table (1) — (N) Booking`.

### ER-диаграмма

![er-diagram](er.png)

## Метрики Prometheus

По адресу http://localhost:3000 доступен сервис grafana со следующими графиками:
- Запросы в секунду
- Частота запросов по эндпоинтам
- Статистика ошибок
- P95 latency

## Дополнительно
- Миграции: файлы Alembic находятся в `app/alembic/versions`.
- Логи пишутся в папку `logs` (см. `docker-compose.yml` и `app/logger_config.py`).
