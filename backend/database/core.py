from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import DatabaseSettings

db_settings = DatabaseSettings()
engine = create_async_engine(
    db_settings.sqlalchemy_url,
    pool_pre_ping=True,
    pool_size=db_settings.db_pool_size,
    max_overflow=db_settings.db_max_overflow,
    pool_timeout=db_settings.db_pool_timeout,
    hide_parameters=True,
)
session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with session_factory() as session:
        yield session
