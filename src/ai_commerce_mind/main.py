from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from ai_commerce_mind.api.router import api_router
from ai_commerce_mind.cache.client import create_redis_client
from ai_commerce_mind.core.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    redis = create_redis_client()

    try:
        await redis.ping()  # pyright: ignore[reportUnknownMemberType]
        app.state.redis = redis

        yield
    finally:
        await redis.aclose()


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.app_debug,
        lifespan=lifespan,
    )

    app.include_router(api_router, prefix="/api/v1")

    return app


app = create_app()
