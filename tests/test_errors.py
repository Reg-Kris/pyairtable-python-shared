"""Tests for error handling module."""

import pytest

from pyairtable_shared.errors import (
    PyAirtableError,
    ValidationError,
    NotFoundError,
    PermissionError,
    AuthenticationError,
    RateLimitError,
)


class TestPyAirtableError:
    """Test base PyAirtable error."""
    
    def test_basic_error(self):
        """Test basic error creation."""
        error = PyAirtableError("Something went wrong")
        
        assert str(error) == "Something went wrong"
        assert error.message == "Something went wrong"
        assert error.error_code == "PYAIRTABLEERROR"
        assert error.status_code == 500
        assert error.details == {}
    
    def test_error_with_details(self):
        """Test error with additional details."""
        error = PyAirtableError(
            message="Test error",
            error_code="TEST_ERROR",
            details={"key": "value"},
            status_code=400,
        )
        
        assert error.error_code == "TEST_ERROR"
        assert error.status_code == 400
        assert error.details == {"key": "value"}
    
    def test_to_dict(self):
        """Test error serialization."""
        error = PyAirtableError(
            message="Test error",
            error_code="TEST_ERROR",
            details={"key": "value"},
        )
        
        result = error.to_dict()
        expected = {
            "error": "TEST_ERROR",
            "message": "Test error",
            "details": {"key": "value"},
        }
        
        assert result == expected


class TestValidationError:
    """Test validation error."""
    
    def test_basic_validation_error(self):
        """Test basic validation error."""
        error = ValidationError("Validation failed")
        
        assert error.message == "Validation failed"
        assert error.error_code == "VALIDATION_ERROR"
        assert error.status_code == 422
    
    def test_validation_error_with_field_errors(self):
        """Test validation error with field-specific errors."""
        field_errors = [
            {"field": "email", "message": "Invalid email format"},
            {"field": "password", "message": "Password too short"},
        ]
        
        error = ValidationError(
            message="Form validation failed",
            field_errors=field_errors,
        )
        
        assert error.field_errors == field_errors
        assert error.details["field_errors"] == field_errors


class TestNotFoundError:
    """Test not found error."""
    
    def test_basic_not_found(self):
        """Test basic not found error."""
        error = NotFoundError()
        
        assert error.message == "Resource not found"
        assert error.error_code == "NOT_FOUND"
        assert error.status_code == 404
    
    def test_not_found_with_resource(self):
        """Test not found error with resource details."""
        error = NotFoundError(resource="User", resource_id="123")
        
        assert error.message == "User with ID '123' not found"
        assert error.details["resource"] == "User"
        assert error.details["resource_id"] == "123"
    
    def test_not_found_custom_message(self):
        """Test not found error with custom message."""
        error = NotFoundError(message="Custom not found message")
        
        assert error.message == "Custom not found message"


class TestPermissionError:
    """Test permission error."""
    
    def test_basic_permission_error(self):
        """Test basic permission error."""
        error = PermissionError()
        
        assert error.message == "Permission denied"
        assert error.error_code == "PERMISSION_DENIED"
        assert error.status_code == 403
    
    def test_permission_error_with_details(self):
        """Test permission error with resource and action."""
        error = PermissionError(
            message="Cannot delete workspace",
            resource="Workspace",
            action="delete",
        )
        
        assert error.message == "Cannot delete workspace"
        assert error.details["resource"] == "Workspace"
        assert error.details["action"] == "delete"


class TestAuthenticationError:
    """Test authentication error."""
    
    def test_basic_auth_error(self):
        """Test basic authentication error."""
        error = AuthenticationError()
        
        assert error.message == "Authentication failed"
        assert error.error_code == "AUTHENTICATION_FAILED"
        assert error.status_code == 401
    
    def test_auth_error_with_type(self):
        """Test authentication error with auth type."""
        error = AuthenticationError(
            message="JWT token expired",
            auth_type="jwt",
        )
        
        assert error.message == "JWT token expired"
        assert error.details["auth_type"] == "jwt"


class TestRateLimitError:
    """Test rate limit error."""
    
    def test_basic_rate_limit_error(self):
        """Test basic rate limit error."""
        error = RateLimitError()
        
        assert error.message == "Rate limit exceeded"
        assert error.error_code == "RATE_LIMIT_EXCEEDED"
        assert error.status_code == 429
    
    def test_rate_limit_error_with_details(self):
        """Test rate limit error with retry details."""
        error = RateLimitError(
            message="Too many requests",
            retry_after=60,
            limit=100,
            window="1h",
        )
        
        assert error.message == "Too many requests"
        assert error.details["retry_after"] == 60
        assert error.details["limit"] == 100
        assert error.details["window"] == "1h"