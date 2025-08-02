"""Logging configuration with structlog."""

import logging
import logging.config
import sys
from typing import Any, Dict

import structlog
from structlog.types import Processor

from pyairtable_shared.config import settings


def configure_logging() -> None:
    """Configure structured logging with structlog."""
    # Shared processors for all loggers
    shared_processors: list[Processor] = [
        # Add timestamp
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        # Add context
        structlog.contextvars.merge_contextvars,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    
    # Add service information
    shared_processors.append(
        structlog.processors.add_context(
            service=settings.logging.service_name,
            version=settings.logging.service_version,
            environment=settings.logging.environment,
        )
    )
    
    # Configure structlog
    if settings.logging.format == "json":
        # JSON output for production
        shared_processors.append(
            structlog.processors.JSONRenderer()
        )
    else:
        # Console output for development
        shared_processors.append(
            structlog.dev.ConsoleRenderer(colors=True)
        )
    
    structlog.configure(
        processors=shared_processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    logging_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "plain": {
                "()": structlog.stdlib.ProcessorFormatter,
                "processor": structlog.processors.JSONRenderer()
                if settings.logging.format == "json"
                else structlog.dev.ConsoleRenderer(colors=True),
            },
        },
        "handlers": {
            "default": {
                "level": settings.logging.level,
                "class": "logging.StreamHandler",
                "stream": sys.stdout,
                "formatter": "plain",
            },
        },
        "loggers": {
            "": {
                "handlers": ["default"],
                "level": settings.logging.level,
                "propagate": True,
            },
            # Reduce noise from third-party libraries
            "uvicorn.access": {
                "handlers": ["default"],
                "level": "WARNING",
                "propagate": False,
            },
            "sqlalchemy.engine": {
                "handlers": ["default"],
                "level": "WARNING",
                "propagate": False,
            },
            "httpx": {
                "handlers": ["default"],
                "level": "WARNING", 
                "propagate": False,
            },
            "redis": {
                "handlers": ["default"],
                "level": "WARNING",
                "propagate": False,
            },
        },
    }
    
    logging.config.dictConfig(logging_config)


def get_logger(name: str = "") -> structlog.BoundLogger:
    """Get a configured logger instance.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Configured structlog logger
    """
    return structlog.get_logger(name)


def mask_sensitive_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Mask sensitive data in log entries.
    
    Args:
        data: Log data dictionary
        
    Returns:
        Dictionary with sensitive data masked
    """
    sensitive_keys = {
        "password", "secret", "token", "key", "authorization",
        "secret_key", "api_key", "access_token", "refresh_token",
        "private_key", "certificate", "credentials", "auth",
    }
    
    masked_data = {}
    
    for key, value in data.items():
        lower_key = key.lower()
        
        # Check if key contains sensitive information
        if any(sensitive in lower_key for sensitive in sensitive_keys):
            if settings.logging.show_values:
                masked_data[key] = value
            else:
                masked_data[key] = "***MASKED***"
        elif isinstance(value, dict):
            # Recursively mask nested dictionaries
            masked_data[key] = mask_sensitive_data(value)
        elif isinstance(value, list):
            # Handle lists that might contain dictionaries
            masked_data[key] = [
                mask_sensitive_data(item) if isinstance(item, dict) else item
                for item in value
            ]
        else:
            masked_data[key] = value
    
    return masked_data


# Processor to mask sensitive data
def mask_sensitive_processor(
    logger: logging.Logger, 
    method_name: str, 
    event_dict: Dict[str, Any]
) -> Dict[str, Any]:
    """Processor to mask sensitive data in log entries."""
    return mask_sensitive_data(event_dict)


# Add the masking processor if not showing values
if not settings.logging.show_values:
    # This would be added to the processors list in configure_logging
    pass