from datetime import tzinfo
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "tables"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"
    SECRET_KEY: str = "secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    TZ: tzinfo = ZoneInfo("Europe/Moscow")
    BOOK_DURATION: int = 2
    OPENING_TIME: int = 12
    CLOSING_TIME: int = 0
    BOOK_CANCEL_DELAY: int = 1

    REDIS_URL: str = "redis://localhost:6379/0"
    FROM_EMAIL: str = "restaurant@gmail.com"
    EMAIL_PASSWORD: str = "password"

    def database_url(self, async_: bool = True) -> str:
        driver = "postgresql+asyncpg" if async_ else "postgresql"
        return f"{driver}://{self.DB_USER}:{self.DB_PASSWORD}@" \
               f"{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"


settings = Settings()
