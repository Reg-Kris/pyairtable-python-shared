"""Standardized error handling for PyAirtable services."""

from pyairtable_shared.errors.exceptions import (
    PyAirtableError,
    ValidationError,
    NotFoundError,
    PermissionError,
    AuthenticationError,
    RateLimitError,
    ServiceUnavailableError,
    DatabaseError,
    CacheError,
    ExternalServiceError,
)
from pyairtable_shared.errors.handlers import (
    setup_exception_handlers,
    pyairtable_exception_handler,
    validation_exception_handler,
    http_exception_handler,
)
from pyairtable_shared.errors.responses import ErrorResponse, ErrorDetail

__all__ = [
    # Exceptions
    "PyAirtableError",
    "ValidationError",
    "NotFoundError", 
    "PermissionError",
    "AuthenticationError",
    "RateLimitError",
    "ServiceUnavailableError",
    "DatabaseError",
    "CacheError",
    "ExternalServiceError",
    # Handlers
    "setup_exception_handlers",
    "pyairtable_exception_handler",
    "validation_exception_handler",
    "http_exception_handler",
    # Responses
    "ErrorResponse",
    "ErrorDetail",
]