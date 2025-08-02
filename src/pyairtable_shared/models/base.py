"""Base model classes."""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import Column, DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID

from pyairtable_shared.database.base import Base
from pyairtable_shared.database.mixins import UUIDPrimaryKeyMixin, TimestampMixin


class BaseModel(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Base model with common fields."""
    
    __abstract__ = True
    
    def to_dict(self) -> dict:
        """Convert model to dictionary."""
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                result[column.name] = value.isoformat()
            elif isinstance(value, Enum):
                result[column.name] = value.value
            else:
                result[column.name] = value
        return result
    
    def update_from_dict(self, data: dict) -> None:
        """Update model from dictionary."""
        for key, value in data.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def __repr__(self) -> str:
        """String representation of model."""
        return f"<{self.__class__.__name__}(id={self.id})>"