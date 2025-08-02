"""SQLAlchemy model mixins."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Column, DateTime, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declared_attr


class UUIDPrimaryKeyMixin:
    """Mixin for UUID primary key."""
    
    @declared_attr
    def id(cls) -> Column[str]:
        """UUID primary key column."""
        return Column(
            UUID(as_uuid=False),
            primary_key=True,
            default=lambda: str(uuid.uuid4()),
            unique=True,
            nullable=False,
        )


class TimestampMixin:
    """Mixin for created_at and updated_at timestamps."""
    
    @declared_attr
    def created_at(cls) -> Column[datetime]:
        """Created at timestamp."""
        return Column(
            DateTime(timezone=True),
            server_default=func.now(),
            nullable=False,
        )
    
    @declared_attr
    def updated_at(cls) -> Column[datetime]:
        """Updated at timestamp."""
        return Column(
            DateTime(timezone=True),
            server_default=func.now(),
            onupdate=func.now(),
            nullable=False,
        )


class SoftDeleteMixin:
    """Mixin for soft delete functionality."""
    
    @declared_attr
    def deleted_at(cls) -> Column[datetime]:
        """Deleted at timestamp."""
        return Column(
            DateTime(timezone=True),
            nullable=True,
        )
    
    @property
    def is_deleted(self) -> bool:
        """Check if record is soft deleted."""
        return self.deleted_at is not None
    
    def soft_delete(self) -> None:
        """Soft delete the record."""
        self.deleted_at = datetime.utcnow()
    
    def restore(self) -> None:
        """Restore soft deleted record."""
        self.deleted_at = None


class TenantMixin:
    """Mixin for tenant-scoped models."""
    
    @declared_attr
    def tenant_id(cls) -> Column[str]:
        """Tenant ID foreign key."""
        return Column(
            UUID(as_uuid=False),
            nullable=False,
            index=True,
        )


class UserTrackingMixin:
    """Mixin for tracking user who created/updated records."""
    
    @declared_attr
    def created_by_id(cls) -> Column[str]:
        """ID of user who created the record."""
        return Column(
            UUID(as_uuid=False),
            nullable=True,
        )
    
    @declared_attr
    def updated_by_id(cls) -> Column[str]:
        """ID of user who last updated the record."""
        return Column(
            UUID(as_uuid=False),
            nullable=True,
        )


class SlugMixin:
    """Mixin for URL-friendly slug field."""
    
    @declared_attr
    def slug(cls) -> Column[str]:
        """URL-friendly slug."""
        return Column(
            String(255),
            unique=True,
            nullable=False,
            index=True,
        )


class VersionMixin:
    """Mixin for optimistic locking with version field."""
    
    @declared_attr
    def version(cls) -> Column[int]:
        """Version for optimistic locking."""
        return Column(
            "version",
            Integer,
            nullable=False,
            default=1,
            server_default="1",
        )


class MetadataMixin:
    """Mixin for JSON metadata field."""
    
    @declared_attr
    def metadata(cls) -> Column[dict]:
        """JSON metadata field."""
        from sqlalchemy.dialects.postgresql import JSONB
        return Column(
            JSONB,
            nullable=True,
            default={},
            server_default="{}",
        )