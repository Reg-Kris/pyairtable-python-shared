"""Database session management with async support."""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from pyairtable_shared.config import settings
from pyairtable_shared.logger import get_logger

logger = get_logger(__name__)

# Global engine instance
_async_engine: Optional[AsyncEngine] = None


def get_async_engine() -> AsyncEngine:
    """Get or create async database engine."""
    global _async_engine
    
    if _async_engine is None:
        _async_engine = create_async_engine(
            str(settings.database.url),
            echo=settings.database.echo,
            pool_size=settings.database.pool_size,
            max_overflow=settings.database.max_overflow,
            pool_timeout=settings.database.pool_timeout,
            pool_recycle=settings.database.pool_recycle,
            pool_pre_ping=True,
            # Use NullPool for testing to avoid connection pool issues
            poolclass=NullPool if settings.environment == "testing" else None,
        )
        logger.info(
            "Created async database engine",
            url=str(settings.database.url).split("@")[-1],  # Hide credentials
            pool_size=settings.database.pool_size,
            max_overflow=settings.database.max_overflow,
        )
    
    return _async_engine


def get_async_session_maker() -> async_sessionmaker[AsyncSession]:
    """Get async session maker."""
    engine = get_async_engine()
    return async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


@asynccontextmanager
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Get async database session context manager."""
    session_maker = get_async_session_maker()
    
    async with session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def create_database() -> None:
    """Create database tables."""
    from pyairtable_shared.database.base import Base
    
    engine = get_async_engine()
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    logger.info("Database tables created successfully")


async def drop_database() -> None:
    """Drop database tables."""
    from pyairtable_shared.database.base import Base
    
    engine = get_async_engine()
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    logger.info("Database tables dropped successfully")


async def check_database_connection() -> bool:
    """Check database connection health."""
    try:
        async with get_async_session() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error("Database connection check failed", error=str(e))
        return False


async def close_database_connections() -> None:
    """Close all database connections."""
    global _async_engine
    
    if _async_engine is not None:
        await _async_engine.dispose()
        _async_engine = None
        logger.info("Database connections closed")


# Context manager for database lifecycle
class DatabaseManager:
    """Database lifecycle manager."""
    
    def __init__(self, create_tables: bool = False) -> None:
        """Initialize database manager.
        
        Args:
            create_tables: Whether to create tables on startup
        """
        self.create_tables = create_tables
    
    async def __aenter__(self) -> "DatabaseManager":
        """Enter async context."""
        if self.create_tables:
            await create_database()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit async context."""
        await close_database_connections()


# Utility functions for testing
async def reset_database() -> None:
    """Reset database by dropping and recreating all tables."""
    await drop_database()
    await create_database()
    logger.info("Database reset completed")


async def wait_for_database(max_retries: int = 30, delay: float = 1.0) -> None:
    """Wait for database to become available.
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Delay between retries in seconds
    """
    for attempt in range(max_retries):
        try:
            if await check_database_connection():
                logger.info("Database is available")
                return
        except Exception as e:
            logger.warning(
                "Database connection attempt failed",
                attempt=attempt + 1,
                max_retries=max_retries,
                error=str(e)
            )
        
        if attempt < max_retries - 1:
            await asyncio.sleep(delay)
    
    raise RuntimeError(f"Database not available after {max_retries} attempts")