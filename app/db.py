from loguru import logger
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from config import settings

engine = create_async_engine(settings.database_url())
async_session = async_sessionmaker(
    engine,
    expire_on_commit=False,
)
logger.info("Database connection established")


class Base(DeclarativeBase):
    pass


async def get_db():
    async with async_session() as session:
        yield session
