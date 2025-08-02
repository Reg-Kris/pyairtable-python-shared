#!/usr/bin/env python3
"""
FastAPI integration example for pyairtable-shared library.

This example shows how to create a FastAPI application using the shared library components.
"""

from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import JSONResponse

from pyairtable_shared import settings, get_logger
from pyairtable_shared.database import get_async_session, create_database, close_database_connections
from pyairtable_shared.cache import get_redis_client, close_redis_connections, CacheManager
from pyairtable_shared.errors import PyAirtableError, NotFoundError, ValidationError
from pyairtable_shared.logger import configure_logging

# Configure logging
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Application starting up")
    
    try:
        # Initialize database
        await create_database()
        logger.info("Database initialized")
        
        # Test Redis connection
        redis = await get_redis_client()
        await redis.ping()
        logger.info("Redis connection established")
        
        yield
        
    finally:
        # Shutdown
        logger.info("Application shutting down")
        await close_database_connections()
        await close_redis_connections()
        logger.info("Application shutdown complete")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Example FastAPI application using pyairtable-shared",
    docs_url=settings.docs_url,
    redoc_url=settings.redoc_url,
    openapi_url=settings.openapi_url,
    lifespan=lifespan,
)


# Error handlers
@app.exception_handler(PyAirtableError)
async def pyairtable_exception_handler(request: Request, exc: PyAirtableError):
    """Handle PyAirtable exceptions."""
    logger.error(
        "PyAirtable error occurred",
        error_code=exc.error_code,
        message=exc.message,
        path=request.url.path,
        method=request.method,
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.to_dict(),
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    logger.error(
        "Unexpected error occurred",
        error=str(exc),
        path=request.url.path,
        method=request.method,
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred",
            "details": {},
        },
    )


# Dependency to get database session
async def get_db_session():
    """Dependency to get database session."""
    async with get_async_session() as session:
        yield session


# Dependency to get cache manager
async def get_cache() -> CacheManager:
    """Dependency to get cache manager."""
    return CacheManager()


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    health_status = {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
        "checks": {}
    }
    
    try:
        # Check database
        async with get_async_session() as session:
            await session.execute("SELECT 1")
        health_status["checks"]["database"] = "healthy"
    except Exception as e:
        health_status["checks"]["database"] = f"unhealthy: {str(e)}"
        health_status["status"] = "unhealthy"
    
    try:
        # Check Redis
        redis = await get_redis_client()
        await redis.ping()
        health_status["checks"]["cache"] = "healthy"
    except Exception as e:
        health_status["checks"]["cache"] = f"unhealthy: {str(e)}"
        health_status["status"] = "unhealthy"
    
    status_code = 200 if health_status["status"] == "healthy" else 503
    return JSONResponse(content=health_status, status_code=status_code)


# Configuration endpoint
@app.get("/config")
async def get_config():
    """Get safe configuration."""
    return settings.model_dump_safe()


# Example API endpoints
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": settings.app_version,
        "environment": settings.environment,
    }


@app.get("/cache/test")
async def test_cache(cache: CacheManager = Depends(get_cache)):
    """Test cache operations."""
    test_key = "api_test_key"
    test_value = {"timestamp": "2024-01-01", "test": True}
    
    # Set value
    await cache.set(test_key, test_value, expire=60)
    
    # Get value
    cached_value = await cache.get(test_key)
    
    # Clean up
    await cache.delete(test_key)
    
    return {
        "message": "Cache test successful",
        "cached_value": cached_value,
    }


@app.get("/database/test")
async def test_database(session = Depends(get_db_session)):
    """Test database operations."""
    result = await session.execute("SELECT NOW() as current_time, 'test' as message")
    row = result.fetchone()
    
    return {
        "message": "Database test successful",
        "current_time": row.current_time.isoformat() if row else None,
        "test_message": row.message if row else None,
    }


@app.get("/error/test/{error_type}")
async def test_error(error_type: str):
    """Test error handling."""
    if error_type == "not_found":
        raise NotFoundError(resource="TestResource", resource_id="123")
    elif error_type == "validation":
        raise ValidationError(
            message="Invalid input data",
            field_errors=[
                {"field": "email", "message": "Invalid email format"},
                {"field": "age", "message": "Must be a positive integer"},
            ]
        )
    elif error_type == "generic":
        raise PyAirtableError("This is a test error", error_code="TEST_ERROR")
    elif error_type == "unexpected":
        raise RuntimeError("This is an unexpected error")
    else:
        return {"message": f"Unknown error type: {error_type}"}


# Middleware example (basic logging)
@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """Basic logging middleware."""
    logger.info(
        "Request started",
        method=request.method,
        path=request.url.path,
        client_ip=request.client.host if request.client else None,
    )
    
    response = await call_next(request)
    
    logger.info(
        "Request completed",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
    )
    
    return response


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "fastapi_integration:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_config=None,  # Use our structured logging
    )