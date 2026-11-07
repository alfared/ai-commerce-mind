
from collections.abc import AsyncGenerator
from importlib import import_module

import pytest
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from ai_commerce_mind.core.config import get_settings
from ai_commerce_mind.db.base import Base

import_module("ai_commerce_mind.db.models")


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession]:
    settings = get_settings()

    if settings.database_url == settings.test_database_url:
        raise RuntimeError(
            "Test database must differ from application database"
        )

    engine = create_async_engine(
        settings.test_database_url,
        pool_pre_ping=True,
    )

    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        session_factory = async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

        async with session_factory() as session:
            try:
                yield session
            finally:
                await session.rollback()

    finally:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)

        await engine.dispose()
