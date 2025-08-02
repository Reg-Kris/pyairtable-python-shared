"""Configuration management for PyAirtable services."""

from pyairtable_shared.config.settings import Settings, get_settings

# Create global settings instance
settings = get_settings()

__all__ = ["Settings", "settings", "get_settings"]