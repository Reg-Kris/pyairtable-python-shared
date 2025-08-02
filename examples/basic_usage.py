#!/usr/bin/env python3
"""
Basic usage example for pyairtable-shared library.

This script demonstrates how to use the core components of the shared library.
"""

import asyncio
from contextlib import asynccontextmanager

from pyairtable_shared import settings, get_logger
from pyairtable_shared.database import get_async_session, create_database
from pyairtable_shared.cache import get_redis_client, CacheManager
from pyairtable_shared.errors import PyAirtableError, NotFoundError


# Configure logging
logger = get_logger(__name__)


async def example_database_usage():
    """Example database operations."""
    logger.info("Testing database operations")
    
    try:
        # Create database if needed
        await create_database()
        
        # Use database session
        async with get_async_session() as session:
            # Your database operations here
            result = await session.execute("SELECT 1 as test")
            row = result.fetchone()
            logger.info("Database test successful", result=row.test if row else None)
            
    except Exception as e:
        logger.error("Database test failed", error=str(e))


async def example_cache_usage():
    """Example cache operations."""
    logger.info("Testing cache operations")
    
    try:
        # Get Redis client
        redis = await get_redis_client()
        await redis.ping()
        
        # Use cache manager
        cache = CacheManager()
        
        # Set and get values
        await cache.set("test_key", {"message": "Hello from cache!"}, expire=60)
        value = await cache.get("test_key")
        
        logger.info("Cache test successful", cached_value=value)
        
        # Clean up
        await cache.delete("test_key")
        
    except Exception as e:
        logger.error("Cache test failed", error=str(e))


async def example_error_handling():
    """Example error handling."""
    logger.info("Testing error handling")
    
    try:
        # Simulate an error condition
        raise NotFoundError(resource="User", resource_id="123")
        
    except PyAirtableError as e:
        logger.error(
            "Caught PyAirtable error",
            error_code=e.error_code,
            message=e.message,
            status_code=e.status_code,
            details=e.details
        )
    except Exception as e:
        logger.error("Unexpected error", error=str(e))


def example_configuration():
    """Example configuration usage."""
    logger.info("Testing configuration")
    
    # Access configuration
    logger.info(
        "Configuration loaded",
        app_name=settings.app_name,
        environment=settings.environment,
        debug=settings.debug,
        database_pool_size=settings.database.pool_size,
        cache_max_connections=settings.cache.max_connections,
    )
    
    # Safe configuration dump (excludes sensitive data)
    safe_config = settings.model_dump_safe()
    logger.info("Safe configuration dump available", keys=list(safe_config.keys()))


@asynccontextmanager
async def application_lifespan():
    """Application lifespan context manager."""
    logger.info("Application starting up")
    
    try:
        # Startup operations
        yield
    finally:
        # Shutdown operations
        from pyairtable_shared.database import close_database_connections
        from pyairtable_shared.cache import close_redis_connections
        
        await close_database_connections()
        await close_redis_connections()
        
        logger.info("Application shutdown complete")


async def main():
    """Main example function."""
    async with application_lifespan():
        # Test configuration
        example_configuration()
        
        # Test error handling
        await example_error_handling()
        
        # Test cache operations
        await example_cache_usage()
        
        # Test database operations
        await example_database_usage()
        
        logger.info("All examples completed successfully")


if __name__ == "__main__":
    # Configure logging first
    from pyairtable_shared.logger import configure_logging
    configure_logging()
    
    # Run examples
    asyncio.run(main())