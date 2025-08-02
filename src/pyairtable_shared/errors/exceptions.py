"""Custom exception classes for PyAirtable services."""

from typing import Any, Dict, Optional, List


class PyAirtableError(Exception):
    """Base exception for all PyAirtable errors."""
    
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        status_code: int = 500,
    ) -> None:
        """Initialize PyAirtable error.
        
        Args:
            message: Error message
            error_code: Specific error code
            details: Additional error details
            status_code: HTTP status code
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__.upper()
        self.details = details or {}
        self.status_code = status_code
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary."""
        return {
            "error": self.error_code,
            "message": self.message,
            "details": self.details,
        }


class ValidationError(PyAirtableError):
    """Validation error."""
    
    def __init__(
        self,
        message: str = "Validation failed",
        field_errors: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> None:
        """Initialize validation error.
        
        Args:
            message: Error message
            field_errors: List of field-specific errors
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=422,
            **kwargs,
        )
        self.field_errors = field_errors or []
        if self.field_errors:
            self.details["field_errors"] = self.field_errors


class NotFoundError(PyAirtableError):
    """Resource not found error."""
    
    def __init__(
        self,
        resource: Optional[str] = None,
        resource_id: Optional[str] = None,
        message: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize not found error.
        
        Args:
            resource: Resource type
            resource_id: Resource ID
            message: Custom error message
            **kwargs: Additional arguments
        """
        if message is None:
            if resource and resource_id:
                message = f"{resource} with ID '{resource_id}' not found"
            elif resource:
                message = f"{resource} not found"
            else:
                message = "Resource not found"
        
        super().__init__(
            message=message,
            error_code="NOT_FOUND",
            status_code=404,
            **kwargs,
        )
        
        if resource:
            self.details["resource"] = resource
        if resource_id:
            self.details["resource_id"] = resource_id


class PermissionError(PyAirtableError):
    """Permission denied error."""
    
    def __init__(
        self,
        message: str = "Permission denied",
        resource: Optional[str] = None,
        action: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize permission error.
        
        Args:
            message: Error message
            resource: Resource being accessed
            action: Action being performed
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="PERMISSION_DENIED",
            status_code=403,
            **kwargs,
        )
        
        if resource:
            self.details["resource"] = resource
        if action:
            self.details["action"] = action


class AuthenticationError(PyAirtableError):
    """Authentication error."""
    
    def __init__(
        self,
        message: str = "Authentication failed",
        auth_type: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize authentication error.
        
        Args:
            message: Error message
            auth_type: Type of authentication
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="AUTHENTICATION_FAILED",
            status_code=401,
            **kwargs,
        )
        
        if auth_type:
            self.details["auth_type"] = auth_type


class RateLimitError(PyAirtableError):
    """Rate limit exceeded error."""
    
    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: Optional[int] = None,
        limit: Optional[int] = None,
        window: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize rate limit error.
        
        Args:
            message: Error message
            retry_after: Seconds to wait before retrying
            limit: Rate limit value
            window: Rate limit window
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="RATE_LIMIT_EXCEEDED",
            status_code=429,
            **kwargs,
        )
        
        if retry_after:
            self.details["retry_after"] = retry_after
        if limit:
            self.details["limit"] = limit
        if window:
            self.details["window"] = window


class ServiceUnavailableError(PyAirtableError):
    """Service unavailable error."""
    
    def __init__(
        self,
        message: str = "Service temporarily unavailable",
        service: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize service unavailable error.
        
        Args:
            message: Error message
            service: Name of unavailable service
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="SERVICE_UNAVAILABLE",
            status_code=503,
            **kwargs,
        )
        
        if service:
            self.details["service"] = service


class DatabaseError(PyAirtableError):
    """Database operation error."""
    
    def __init__(
        self,
        message: str = "Database operation failed",
        operation: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize database error.
        
        Args:
            message: Error message
            operation: Database operation that failed
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="DATABASE_ERROR",
            status_code=500,
            **kwargs,
        )
        
        if operation:
            self.details["operation"] = operation


class CacheError(PyAirtableError):
    """Cache operation error."""
    
    def __init__(
        self,
        message: str = "Cache operation failed",
        operation: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize cache error.
        
        Args:
            message: Error message
            operation: Cache operation that failed
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="CACHE_ERROR",
            status_code=500,
            **kwargs,
        )
        
        if operation:
            self.details["operation"] = operation


class ExternalServiceError(PyAirtableError):
    """External service error."""
    
    def __init__(
        self,
        message: str = "External service error",
        service: Optional[str] = None,
        status_code: Optional[int] = None,
        **kwargs,
    ) -> None:
        """Initialize external service error.
        
        Args:
            message: Error message
            service: Name of external service
            status_code: HTTP status code from external service
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="EXTERNAL_SERVICE_ERROR",
            status_code=status_code or 502,
            **kwargs,
        )
        
        if service:
            self.details["service"] = service


class ConfigurationError(PyAirtableError):
    """Configuration error."""
    
    def __init__(
        self,
        message: str = "Configuration error",
        config_key: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize configuration error.
        
        Args:
            message: Error message
            config_key: Configuration key that caused the error
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="CONFIGURATION_ERROR",
            status_code=500,
            **kwargs,
        )
        
        if config_key:
            self.details["config_key"] = config_key


class BusinessLogicError(PyAirtableError):
    """Business logic error."""
    
    def __init__(
        self,
        message: str,
        rule: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize business logic error.
        
        Args:
            message: Error message
            rule: Business rule that was violated
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="BUSINESS_LOGIC_ERROR",
            status_code=400,
            **kwargs,
        )
        
        if rule:
            self.details["rule"] = rule


class ConflictError(PyAirtableError):
    """Resource conflict error."""
    
    def __init__(
        self,
        message: str = "Resource conflict",
        resource: Optional[str] = None,
        conflict_field: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize conflict error.
        
        Args:
            message: Error message
            resource: Resource type
            conflict_field: Field that caused the conflict
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="CONFLICT",
            status_code=409,
            **kwargs,
        )
        
        if resource:
            self.details["resource"] = resource
        if conflict_field:
            self.details["conflict_field"] = conflict_field


class TimeoutError(PyAirtableError):
    """Operation timeout error."""
    
    def __init__(
        self,
        message: str = "Operation timed out",
        timeout: Optional[float] = None,
        operation: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize timeout error.
        
        Args:
            message: Error message
            timeout: Timeout value in seconds
            operation: Operation that timed out
            **kwargs: Additional arguments
        """
        super().__init__(
            message=message,
            error_code="TIMEOUT",
            status_code=408,
            **kwargs,
        )
        
        if timeout:
            self.details["timeout"] = timeout
        if operation:
            self.details["operation"] = operation