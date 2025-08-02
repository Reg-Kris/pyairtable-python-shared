"""PyAirtable Python Shared Library.

A comprehensive shared library for PyAirtable microservices providing:
- Configuration management
- Database utilities with async support
- Cache utilities with Redis
- FastAPI middleware components
- Standardized error handling
- Structured logging
- Prometheus metrics
- Health check utilities
- Common models and DTOs
- HTTP clients for Go services
- Event bus integration
- Testing utilities
"""

__version__ = "0.1.0"
__author__ = "PyAirtable Team"
__email__ = "team@pyairtable.com"

# Core exports
from pyairtable_shared.config import settings
from pyairtable_shared.errors import PyAirtableError, ValidationError, NotFoundError
from pyairtable_shared.logger import get_logger

__all__ = [
    "__version__",
    "__author__",
    "__email__",
    "settings",
    "PyAirtableError",
    "ValidationError", 
    "NotFoundError",
    "get_logger",
]