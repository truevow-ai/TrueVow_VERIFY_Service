"""
TrueVow VERIFY Service - Database Connection
Routes to per-tenant databases (same pattern as Tenant App)
Certificates are stored in 'verify' schema within each tenant's database

Architecture:
- Each tenant has their own database (intake_oakwood_law, intake_smith_firm, etc.)
- VERIFY service routes to tenant's database based on tenant_id from request
- Certificates stored in verify.blockchain_certificates table per tenant
"""

import logging
from typing import Optional
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

from app.config import settings

logger = logging.getLogger(__name__)

engine = None
AsyncSessionLocal = None
Base = declarative_base()

if settings.database_url:
    engine = create_async_engine(
        settings.database_url,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        echo=False
    )
    AsyncSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False
    )


async def get_db() -> AsyncSession:
    if not AsyncSessionLocal:
        raise RuntimeError("Database not configured")
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    if not engine:
        logger.info("Database not configured — skipping init")
        return
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database initialized")


async def close_db():
    if engine:
        await engine.dispose()
    logger.info("Database connections closed")
