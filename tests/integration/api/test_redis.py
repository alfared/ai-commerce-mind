from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis
from redis.exceptions import ConnectionError
from sqlalchemy.ext.asyncio import AsyncSession

from ai_commerce_mind.cache.dependencies import RedisClient, get_redis
from ai_commerce_mind.db.session import get_db_session
from ai_commerce_mind.main import create_app


@pytest.mark.asyncio
async def test_redis_lifespan() -> None:
    app = create_app()

    async with app.router.lifespan_context(app):
        redis: Redis = app.state.redis

        result = await redis.ping()  # pyright: ignore[reportUnknownMemberType]

        assert result is True


@pytest.mark.asyncio
async def test_redis_dependency() -> None:
    app = create_app()

    @app.get("/test/redis")
    async def test_endpoint(
        redis: RedisClient,
    ) -> dict[str, bool]:
        result = await redis.ping()  # pyright: ignore[reportUnknownMemberType]

        return {"redis": result}

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            response = await client.get("/test/redis")

    assert response.status_code == 200
    assert response.json() == {"redis": True}


@pytest.mark.asyncio
async def test_redis_lifespan_closes_client() -> None:
    app = create_app()

    ping_mock = AsyncMock(return_value=True)
    close_mock = AsyncMock()

    redis_mock = MagicMock(spec=Redis)
    redis_mock.ping = ping_mock
    redis_mock.aclose = close_mock

    with patch(
        "ai_commerce_mind.main.create_redis_client",
        return_value=redis_mock,
    ):
        async with app.router.lifespan_context(app):
            assert app.state.redis is redis_mock

            ping_mock.assert_awaited_once()
            close_mock.assert_not_awaited()

        close_mock.assert_awaited_once()


@pytest.mark.asyncio
async def test_readiness_fails_when_redis_unavailable() -> None:
    app = create_app()

    ping_mock = AsyncMock(
        side_effect=ConnectionError("Redis unavailable"),
    )

    redis_mock = MagicMock(spec=Redis)
    redis_mock.ping = ping_mock

    execute_mock = AsyncMock()

    session_mock = MagicMock(spec=AsyncSession)
    session_mock.execute = execute_mock

    app.dependency_overrides[get_redis] = lambda: redis_mock
    app.dependency_overrides[get_db_session] = lambda: session_mock

    try:
        transport = ASGITransport(
            app=app,
            raise_app_exceptions=False,
        )

        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            response = await client.get("/api/v1/ready")

        assert response.status_code == 500

        execute_mock.assert_awaited_once()
        ping_mock.assert_awaited_once()

    finally:
        app.dependency_overrides.clear()
