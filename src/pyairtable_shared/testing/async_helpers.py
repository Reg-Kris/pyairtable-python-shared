"""Async testing helpers."""

import asyncio
import unittest
from typing import Any, Callable, Coroutine
from unittest.mock import AsyncMock, MagicMock


class AsyncTestCase(unittest.TestCase):
    """Base test case with async support."""
    
    def setUp(self) -> None:
        """Set up test case."""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
    
    def tearDown(self) -> None:
        """Tear down test case."""
        self.loop.close()
    
    def run_async(self, coro: Coroutine[Any, Any, Any]) -> Any:
        """Run async coroutine in test."""
        return self.loop.run_until_complete(coro)


def async_mock(*args, **kwargs) -> AsyncMock:
    """Create async mock."""
    return AsyncMock(*args, **kwargs)


def sync_mock(*args, **kwargs) -> MagicMock:
    """Create sync mock."""
    return MagicMock(*args, **kwargs)


async def async_context_manager_mock():
    """Mock async context manager."""
    class AsyncContextManagerMock:
        async def __aenter__(self):
            return self
        
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass
    
    return AsyncContextManagerMock()