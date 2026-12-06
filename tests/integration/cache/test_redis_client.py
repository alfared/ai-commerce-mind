from collections.abc import AsyncGenerator
from uuid import uuid4

import pytest
from redis.asyncio import Redis

from ai_commerce_mind.cache.client import create_redis_client


@pytest.fixture
async def redis_client() -> AsyncGenerator[Redis]:
    client = create_redis_client()

    try:
        yield client
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_redis_ping(redis_client: Redis) -> None:
    result = await redis_client.ping()  # pyright: ignore[reportUnknownMemberType]

    assert result is True


@pytest.mark.asyncio
async def test_redis_set_get_delete(redis_client: Redis) -> None:
    key = f"acm:test:{uuid4().hex}"
    value = "redis-integration-ok"

    try:
        await redis_client.set(key, value)  # pyright: ignore[reportUnknownMemberType]

        result = await redis_client.get(key)  # pyright: ignore[reportUnknownMemberType]

        assert result == value

        await redis_client.delete(key)  # pyright: ignore[reportUnknownMemberType]

        deleted_value = await redis_client.get(key)  # pyright: ignore[reportUnknownMemberType]

        assert deleted_value is None
    finally:
        await redis_client.delete(key)  # pyright: ignore[reportUnknownMemberType]
