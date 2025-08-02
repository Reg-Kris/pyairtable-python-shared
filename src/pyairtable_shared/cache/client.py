"""Redis client management with async support."""

import asyncio
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator, Dict, List, Optional, Union
from urllib.parse import urlparse

import orjson
import redis.asyncio as redis
from redis.asyncio import ConnectionPool, Redis

from pyairtable_shared.config import settings
from pyairtable_shared.logger import get_logger

logger = get_logger(__name__)

# Global Redis client instance
_redis_client: Optional[Redis] = None
_connection_pool: Optional[ConnectionPool] = None


def _create_connection_pool() -> ConnectionPool:
    """Create Redis connection pool."""
    url = str(settings.cache.url)
    parsed_url = urlparse(url)
    
    return ConnectionPool(
        host=parsed_url.hostname or "localhost",
        port=parsed_url.port or 6379,
        db=int(parsed_url.path.lstrip("/")) if parsed_url.path else 0,
        password=parsed_url.password,
        username=parsed_url.username,
        encoding=settings.cache.encoding,
        decode_responses=settings.cache.decode_responses,
        max_connections=settings.cache.max_connections,
        socket_timeout=settings.cache.socket_timeout,
        socket_connect_timeout=settings.cache.socket_connect_timeout,
        retry_on_timeout=settings.cache.retry_on_timeout,
        health_check_interval=settings.cache.health_check_interval,
    )


async def get_redis_client() -> Redis:
    """Get or create async Redis client."""
    global _redis_client, _connection_pool
    
    if _redis_client is None:
        _connection_pool = _create_connection_pool()
        _redis_client = Redis(connection_pool=_connection_pool)
        
        logger.info(
            "Created Redis client",
            url=str(settings.cache.url).split("@")[-1],  # Hide credentials
            max_connections=settings.cache.max_connections,
        )
    
    return _redis_client


async def close_redis_connections() -> None:
    """Close Redis connections."""
    global _redis_client, _connection_pool
    
    if _redis_client is not None:
        await _redis_client.close()
        _redis_client = None
    
    if _connection_pool is not None:
        await _connection_pool.disconnect()
        _connection_pool = None
    
    logger.info("Redis connections closed")


async def check_redis_connection() -> bool:
    """Check Redis connection health."""
    try:
        client = await get_redis_client()
        await client.ping()
        return True
    except Exception as e:
        logger.error("Redis connection check failed", error=str(e))
        return False


async def wait_for_redis(max_retries: int = 30, delay: float = 1.0) -> None:
    """Wait for Redis to become available.
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Delay between retries in seconds
    """
    for attempt in range(max_retries):
        try:
            if await check_redis_connection():
                logger.info("Redis is available")
                return
        except Exception as e:
            logger.warning(
                "Redis connection attempt failed",
                attempt=attempt + 1,
                max_retries=max_retries,
                error=str(e)
            )
        
        if attempt < max_retries - 1:
            await asyncio.sleep(delay)
    
    raise RuntimeError(f"Redis not available after {max_retries} attempts")


class CacheManager:
    """High-level cache manager with JSON serialization."""
    
    def __init__(self, redis_client: Optional[Redis] = None) -> None:
        """Initialize cache manager.
        
        Args:
            redis_client: Redis client instance (optional)
        """
        self._redis_client = redis_client
    
    async def _get_client(self) -> Redis:
        """Get Redis client."""
        if self._redis_client is None:
            self._redis_client = await get_redis_client()
        return self._redis_client
    
    async def get(
        self, 
        key: str, 
        default: Any = None,
        deserialize: bool = True,
    ) -> Any:
        """Get value from cache.
        
        Args:
            key: Cache key
            default: Default value if key not found
            deserialize: Whether to deserialize JSON
            
        Returns:
            Cached value or default
        """
        try:
            client = await self._get_client()
            value = await client.get(key)
            
            if value is None:
                return default
            
            if deserialize and isinstance(value, (str, bytes)):
                try:
                    return orjson.loads(value)
                except orjson.JSONDecodeError:
                    logger.warning("Failed to deserialize cached value", key=key)
                    return value
            
            return value
        except Exception as e:
            logger.error("Cache get failed", key=key, error=str(e))
            return default
    
    async def set(
        self,
        key: str,
        value: Any,
        expire: Optional[int] = None,
        serialize: bool = True,
    ) -> bool:
        """Set value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
            expire: Expiration time in seconds
            serialize: Whether to serialize as JSON
            
        Returns:
            True if successful, False otherwise
        """
        try:
            client = await self._get_client()
            
            if serialize and not isinstance(value, (str, bytes)):
                value = orjson.dumps(value)
            
            result = await client.set(key, value, ex=expire)
            return bool(result)
        except Exception as e:
            logger.error("Cache set failed", key=key, error=str(e))
            return False
    
    async def delete(self, *keys: str) -> int:
        """Delete keys from cache.
        
        Args:
            *keys: Keys to delete
            
        Returns:
            Number of keys deleted
        """
        try:
            client = await self._get_client()
            return await client.delete(*keys)
        except Exception as e:
            logger.error("Cache delete failed", keys=keys, error=str(e))
            return 0
    
    async def exists(self, *keys: str) -> int:
        """Check if keys exist in cache.
        
        Args:
            *keys: Keys to check
            
        Returns:
            Number of existing keys
        """
        try:
            client = await self._get_client()
            return await client.exists(*keys)
        except Exception as e:
            logger.error("Cache exists check failed", keys=keys, error=str(e))
            return 0
    
    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration for key.
        
        Args:
            key: Cache key
            seconds: Expiration time in seconds
            
        Returns:
            True if successful, False otherwise
        """
        try:
            client = await self._get_client()
            result = await client.expire(key, seconds)
            return bool(result)
        except Exception as e:
            logger.error("Cache expire failed", key=key, error=str(e))
            return False
    
    async def ttl(self, key: str) -> int:
        """Get time to live for key.
        
        Args:
            key: Cache key
            
        Returns:
            TTL in seconds (-1 if no expiry, -2 if key doesn't exist)
        """
        try:
            client = await self._get_client()
            return await client.ttl(key)
        except Exception as e:
            logger.error("Cache TTL check failed", key=key, error=str(e))
            return -2
    
    async def flush(self, pattern: Optional[str] = None) -> int:
        """Flush cache keys matching pattern.
        
        Args:
            pattern: Key pattern (default: flush all)
            
        Returns:
            Number of keys deleted
        """
        try:
            client = await self._get_client()
            
            if pattern:
                keys = await client.keys(pattern)
                if keys:
                    return await client.delete(*keys)
                return 0
            else:
                await client.flushdb()
                return 1
        except Exception as e:
            logger.error("Cache flush failed", pattern=pattern, error=str(e))
            return 0
    
    async def mget(
        self, 
        *keys: str, 
        deserialize: bool = True
    ) -> List[Any]:
        """Get multiple values from cache.
        
        Args:
            *keys: Cache keys
            deserialize: Whether to deserialize JSON values
            
        Returns:
            List of values (None for missing keys)
        """
        try:
            client = await self._get_client()
            values = await client.mget(*keys)
            
            if deserialize:
                result = []
                for value in values:
                    if value is None:
                        result.append(None)
                    elif isinstance(value, (str, bytes)):
                        try:
                            result.append(orjson.loads(value))
                        except orjson.JSONDecodeError:
                            result.append(value)
                    else:
                        result.append(value)
                return result
            
            return values
        except Exception as e:
            logger.error("Cache mget failed", keys=keys, error=str(e))
            return [None] * len(keys)
    
    async def mset(
        self,
        mapping: Dict[str, Any],
        serialize: bool = True,
    ) -> bool:
        """Set multiple key-value pairs.
        
        Args:
            mapping: Dictionary of key-value pairs
            serialize: Whether to serialize values as JSON
            
        Returns:
            True if successful, False otherwise
        """
        try:
            client = await self._get_client()
            
            if serialize:
                processed_mapping = {}
                for key, value in mapping.items():
                    if isinstance(value, (str, bytes)):
                        processed_mapping[key] = value
                    else:
                        processed_mapping[key] = orjson.dumps(value)
                mapping = processed_mapping
            
            result = await client.mset(mapping)
            return bool(result)
        except Exception as e:
            logger.error("Cache mset failed", error=str(e))
            return False
    
    async def incr(self, key: str, amount: int = 1) -> int:
        """Increment counter.
        
        Args:
            key: Counter key
            amount: Increment amount
            
        Returns:
            New counter value
        """
        try:
            client = await self._get_client()
            return await client.incrby(key, amount)
        except Exception as e:
            logger.error("Cache incr failed", key=key, error=str(e))
            return 0
    
    async def decr(self, key: str, amount: int = 1) -> int:
        """Decrement counter.
        
        Args:
            key: Counter key
            amount: Decrement amount
            
        Returns:
            New counter value
        """
        try:
            client = await self._get_client()
            return await client.decrby(key, amount)
        except Exception as e:
            logger.error("Cache decr failed", key=key, error=str(e))
            return 0
    
    async def sadd(self, key: str, *members: Any) -> int:
        """Add members to set.
        
        Args:
            key: Set key
            *members: Members to add
            
        Returns:
            Number of members added
        """
        try:
            client = await self._get_client()
            # Serialize complex objects
            serialized_members = []
            for member in members:
                if isinstance(member, (str, bytes, int, float)):
                    serialized_members.append(member)
                else:
                    serialized_members.append(orjson.dumps(member))
            
            return await client.sadd(key, *serialized_members)
        except Exception as e:
            logger.error("Cache sadd failed", key=key, error=str(e))
            return 0
    
    async def smembers(self, key: str, deserialize: bool = True) -> set:
        """Get all members of set.
        
        Args:
            key: Set key
            deserialize: Whether to deserialize JSON members
            
        Returns:
            Set of members
        """
        try:
            client = await self._get_client()
            members = await client.smembers(key)
            
            if deserialize:
                result = set()
                for member in members:
                    if isinstance(member, (str, bytes)):
                        try:
                            result.add(orjson.loads(member))
                        except orjson.JSONDecodeError:
                            result.add(member)
                    else:
                        result.add(member)
                return result
            
            return members
        except Exception as e:
            logger.error("Cache smembers failed", key=key, error=str(e))
            return set()


@asynccontextmanager
async def cache_context() -> AsyncGenerator[CacheManager, None]:
    """Context manager for cache operations."""
    cache = CacheManager()
    try:
        yield cache
    finally:
        # Cleanup if needed
        pass