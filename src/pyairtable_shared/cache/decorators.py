"""Cache decorators for function result caching."""

import asyncio
import hashlib
import inspect
from functools import wraps
from typing import Any, Awaitable, Callable, Optional, TypeVar, Union

import orjson

from pyairtable_shared.cache.client import CacheManager
from pyairtable_shared.cache.keys import CacheKeyBuilder
from pyairtable_shared.logger import get_logger

logger = get_logger(__name__)

F = TypeVar("F", bound=Callable[..., Any])


def _generate_cache_key(
    func: Callable[..., Any],
    args: tuple,
    kwargs: dict,
    prefix: Optional[str] = None,
) -> str:
    """Generate cache key from function and arguments."""
    # Create function identifier
    func_name = f"{func.__module__}.{func.__qualname__}"
    
    # Create arguments hash
    args_data = {
        "args": args,
        "kwargs": kwargs,
    }
    args_json = orjson.dumps(args_data, sort_keys=True)
    args_hash = hashlib.sha256(args_json).hexdigest()[:16]
    
    # Build cache key
    key_builder = CacheKeyBuilder()
    if prefix:
        key_builder.add_prefix(prefix)
    
    return key_builder.add_prefix("func_cache").add_component(func_name).add_component(args_hash).build()


def cache_result(
    expire: Optional[int] = 3600,
    prefix: Optional[str] = None,
    key_func: Optional[Callable[..., str]] = None,
    skip_cache: Optional[Callable[..., bool]] = None,
) -> Callable[[F], F]:
    """Decorator to cache function results.
    
    Args:
        expire: Cache expiration time in seconds (None for no expiration)
        prefix: Cache key prefix
        key_func: Custom function to generate cache key
        skip_cache: Function to determine if cache should be skipped
        
    Returns:
        Decorated function
    """
    def decorator(func: F) -> F:
        is_async = asyncio.iscoroutinefunction(func)
        
        if is_async:
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                # Check if cache should be skipped
                if skip_cache and skip_cache(*args, **kwargs):
                    return await func(*args, **kwargs)
                
                # Generate cache key
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = _generate_cache_key(func, args, kwargs, prefix)
                
                # Try to get from cache
                cache = CacheManager()
                cached_result = await cache.get(cache_key)
                
                if cached_result is not None:
                    logger.debug("Cache hit", func=func.__name__, key=cache_key)
                    return cached_result
                
                # Execute function and cache result
                logger.debug("Cache miss", func=func.__name__, key=cache_key)
                result = await func(*args, **kwargs)
                
                # Cache the result
                await cache.set(cache_key, result, expire=expire)
                
                return result
            
            return async_wrapper
        else:
            @wraps(func)
            def sync_wrapper(*args, **kwargs):
                # For sync functions, we need to handle caching differently
                # This is a simplified version - in practice, you might want
                # to use a sync Redis client or run async operations in a thread
                return func(*args, **kwargs)
            
            return sync_wrapper
    
    return decorator


def invalidate_cache(
    patterns: Union[str, list[str]],
    prefix: Optional[str] = None,
) -> Callable[[F], F]:
    """Decorator to invalidate cache patterns after function execution.
    
    Args:
        patterns: Cache key patterns to invalidate
        prefix: Cache key prefix
        
    Returns:
        Decorated function
    """
    if isinstance(patterns, str):
        patterns = [patterns]
    
    def decorator(func: F) -> F:
        is_async = asyncio.iscoroutinefunction(func)
        
        if is_async:
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                result = await func(*args, **kwargs)
                
                # Invalidate cache patterns
                cache = CacheManager()
                key_builder = CacheKeyBuilder()
                if prefix:
                    key_builder.add_prefix(prefix)
                
                for pattern in patterns:
                    full_pattern = key_builder.add_component(pattern).build()
                    deleted_count = await cache.flush(full_pattern)
                    logger.debug(
                        "Cache invalidated",
                        func=func.__name__,
                        pattern=full_pattern,
                        deleted_count=deleted_count,
                    )
                
                return result
            
            return async_wrapper
        else:
            @wraps(func)
            def sync_wrapper(*args, **kwargs):
                result = func(*args, **kwargs)
                # For sync functions, cache invalidation would need to be handled differently
                return result
            
            return sync_wrapper
    
    return decorator


def cache_method_result(
    expire: Optional[int] = 3600,
    include_self: bool = True,
    key_attrs: Optional[list[str]] = None,
) -> Callable[[F], F]:
    """Decorator to cache class method results.
    
    Args:
        expire: Cache expiration time in seconds
        include_self: Whether to include self in cache key generation
        key_attrs: Specific attributes of self to include in cache key
        
    Returns:
        Decorated method
    """
    def decorator(func: F) -> F:
        is_async = asyncio.iscoroutinefunction(func)
        
        if is_async:
            @wraps(func)
            async def async_wrapper(self, *args, **kwargs):
                # Generate cache key
                func_name = f"{self.__class__.__module__}.{self.__class__.__name__}.{func.__name__}"
                
                # Handle self in cache key
                cache_args = args
                cache_kwargs = kwargs.copy()
                
                if include_self:
                    if key_attrs:
                        # Use specific attributes from self
                        self_data = {attr: getattr(self, attr, None) for attr in key_attrs}
                        cache_kwargs["__self__"] = self_data
                    else:
                        # Use object ID (less reliable but faster)
                        cache_kwargs["__self_id__"] = id(self)
                
                args_data = {
                    "args": cache_args,
                    "kwargs": cache_kwargs,
                }
                args_json = orjson.dumps(args_data, sort_keys=True)
                args_hash = hashlib.sha256(args_json).hexdigest()[:16]
                
                cache_key = f"method_cache:{func_name}:{args_hash}"
                
                # Try to get from cache
                cache = CacheManager()
                cached_result = await cache.get(cache_key)
                
                if cached_result is not None:
                    logger.debug("Method cache hit", method=func_name, key=cache_key)
                    return cached_result
                
                # Execute method and cache result
                logger.debug("Method cache miss", method=func_name, key=cache_key)
                result = await func(self, *args, **kwargs)
                
                # Cache the result
                await cache.set(cache_key, result, expire=expire)
                
                return result
            
            return async_wrapper
        else:
            @wraps(func)
            def sync_wrapper(self, *args, **kwargs):
                return func(self, *args, **kwargs)
            
            return sync_wrapper
    
    return decorator