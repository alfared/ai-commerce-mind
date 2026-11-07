
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm.exc import StaleDataError

from ai_commerce_mind.core.config import get_settings
from ai_commerce_mind.modules.organization.models import Organization


async def test_concurrent_updates_raise_stale_data_error(
    db_session: AsyncSession,
) -> None:
    settings = get_settings()

    if settings.database_url == settings.test_database_url:
        raise RuntimeError("Test database must differ from application database")

    engine = create_async_engine(
        settings.test_database_url,
        pool_pre_ping=True,
    )
    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    organization_id = None

    try:
        async with session_factory() as setup_session:
            organization = Organization(
                name="Concurrency Original",
                slug=f"concurrency-{uuid4().hex}",
            )
            setup_session.add(organization)
            await setup_session.commit()

            organization_id = organization.id
            assert organization.version == 1

        async with (
            session_factory() as first_session,
            session_factory() as second_session,
        ):
            first = await first_session.get(Organization, organization_id)
            second = await second_session.get(Organization, organization_id)

            assert first is not None
            assert second is not None
            assert first.version == second.version == 1

            first.name = "Updated By First Session"
            await first_session.commit()

            assert first.version == 2

            second.name = "Updated By Second Session"

            with pytest.raises(StaleDataError):
                await second_session.commit()

            await second_session.rollback()

        async with session_factory() as verify_session:
            saved = await verify_session.get(Organization, organization_id)

            assert saved is not None
            assert saved.name == "Updated By First Session"
            assert saved.version == 2

    finally:
        try:
            if organization_id is not None:
                async with session_factory() as cleanup_session:
                    organization = await cleanup_session.get(
                        Organization,
                        organization_id,
                    )
                    if organization is not None:
                        await cleanup_session.delete(organization)
                        await cleanup_session.commit()
        finally:
            await engine.dispose()
