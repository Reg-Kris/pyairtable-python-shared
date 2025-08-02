"""Tests for configuration module."""

import pytest
from unittest.mock import patch

from pyairtable_shared.config import Settings, get_settings


class TestSettings:
    """Test settings configuration."""
    
    def test_default_values(self):
        """Test default configuration values."""
        settings = Settings()
        
        assert settings.app_name == "PyAirtable Service" 
        assert settings.environment == "development"
        assert settings.debug is False
        assert settings.api_v1_prefix == "/api/v1"
    
    def test_database_settings(self):
        """Test database configuration."""
        settings = Settings()
        
        assert settings.database.pool_size == 5
        assert settings.database.max_overflow == 10
        assert settings.database.echo is False
    
    def test_cache_settings(self):
        """Test cache configuration."""
        settings = Settings()
        
        assert settings.cache.encoding == "utf-8"
        assert settings.cache.decode_responses is True
        assert settings.cache.max_connections == 10
    
    def test_security_settings(self):
        """Test security configuration."""
        settings = Settings()
        
        assert settings.security.algorithm == "HS256"
        assert settings.security.access_token_expire_minutes == 30
        assert settings.security.password_min_length == 8
    
    @patch.dict("os.environ", {"LOG_LEVEL": "DEBUG", "DEBUG": "true"})
    def test_environment_override(self):
        """Test environment variable override."""
        settings = Settings()
        
        assert settings.logging.level == "DEBUG"
        assert settings.debug is True
    
    def test_model_dump_safe(self):
        """Test safe model dump excludes sensitive data."""
        settings = Settings()
        safe_data = settings.model_dump_safe()
        
        # Should not contain sensitive data
        assert "secret_key" not in str(safe_data)
    
    def test_get_settings_cached(self):
        """Test settings caching."""
        settings1 = get_settings()
        settings2 = get_settings()
        
        assert settings1 is settings2  # Same instance due to LRU cache
    
    def test_environment_validation(self):
        """Test environment validation."""
        with pytest.raises(ValueError):
            Settings(environment="invalid_environment")
    
    def test_log_level_validation(self):
        """Test log level validation."""
        with pytest.raises(ValueError):
            Settings(logging={"level": "INVALID"})