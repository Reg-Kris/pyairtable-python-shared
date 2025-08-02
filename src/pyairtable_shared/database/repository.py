"""Base repository pattern for database operations."""

from typing import Any, Dict, Generic, List, Optional, Sequence, Type, TypeVar, Union

from sqlalchemy import and_, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from pyairtable_shared.database.base import Base
from pyairtable_shared.logger import get_logger

logger = get_logger(__name__)

ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType")
UpdateSchemaType = TypeVar("UpdateSchemaType")


class BaseRepository(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """Base repository with common CRUD operations."""
    
    def __init__(self, model: Type[ModelType], session: AsyncSession) -> None:
        """Initialize repository.
        
        Args:
            model: SQLAlchemy model class
            session: Async database session
        """
        self.model = model
        self.session = session
    
    async def get(self, id: Any) -> Optional[ModelType]:
        """Get single record by ID.
        
        Args:
            id: Record ID
            
        Returns:
            Model instance or None if not found
        """
        result = await self.session.execute(
            select(self.model).where(self.model.id == id)
        )
        return result.scalar_one_or_none()
    
    async def get_multi(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[str] = None,
        order_desc: bool = False,
        relations: Optional[List[str]] = None,
    ) -> List[ModelType]:
        """Get multiple records with filtering and pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            filters: Dictionary of field filters
            order_by: Field to order by
            order_desc: Whether to order in descending order
            relations: List of relationships to eagerly load
            
        Returns:
            List of model instances
        """
        query = select(self.model)
        
        # Apply filters
        if filters:
            conditions = []
            for field, value in filters.items():
                if hasattr(self.model, field):
                    if isinstance(value, list):
                        conditions.append(getattr(self.model, field).in_(value))
                    else:
                        conditions.append(getattr(self.model, field) == value)
            
            if conditions:
                query = query.where(and_(*conditions))
        
        # Apply ordering
        if order_by and hasattr(self.model, order_by):
            order_field = getattr(self.model, order_by)
            if order_desc:
                query = query.order_by(order_field.desc())
            else:
                query = query.order_by(order_field)
        
        # Apply eager loading
        if relations:
            for relation in relations:
                if hasattr(self.model, relation):
                    query = query.options(selectinload(getattr(self.model, relation)))
        
        # Apply pagination
        query = query.offset(skip).limit(limit)
        
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def get_by_field(
        self, 
        field: str, 
        value: Any,
        relations: Optional[List[str]] = None,
    ) -> Optional[ModelType]:
        """Get single record by field value.
        
        Args:
            field: Field name
            value: Field value
            relations: List of relationships to eagerly load
            
        Returns:
            Model instance or None if not found
        """
        if not hasattr(self.model, field):
            raise ValueError(f"Model {self.model.__name__} has no field '{field}'")
        
        query = select(self.model).where(getattr(self.model, field) == value)
        
        # Apply eager loading
        if relations:
            for relation in relations:
                if hasattr(self.model, relation):
                    query = query.options(selectinload(getattr(self.model, relation)))
        
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def create(self, *, obj_in: CreateSchemaType) -> ModelType:
        """Create new record.
        
        Args:
            obj_in: Creation schema
            
        Returns:
            Created model instance
        """
        if hasattr(obj_in, "model_dump"):
            # Pydantic model
            obj_data = obj_in.model_dump()
        elif hasattr(obj_in, "dict"):
            # Pydantic model (older versions)
            obj_data = obj_in.dict()
        else:
            # Dictionary or other object
            obj_data = dict(obj_in) if not isinstance(obj_in, dict) else obj_in
        
        db_obj = self.model(**obj_data)
        self.session.add(db_obj)
        await self.session.flush()
        await self.session.refresh(db_obj)
        
        logger.debug(
            "Created record",
            model=self.model.__name__,
            id=getattr(db_obj, "id", None),
        )
        
        return db_obj
    
    async def update(
        self, 
        *, 
        db_obj: ModelType, 
        obj_in: Union[UpdateSchemaType, Dict[str, Any]]
    ) -> ModelType:
        """Update existing record.
        
        Args:
            db_obj: Existing model instance
            obj_in: Update schema or dictionary
            
        Returns:
            Updated model instance
        """
        if hasattr(obj_in, "model_dump"):
            update_data = obj_in.model_dump(exclude_unset=True)
        elif hasattr(obj_in, "dict"):
            update_data = obj_in.dict(exclude_unset=True)
        else:
            update_data = dict(obj_in) if not isinstance(obj_in, dict) else obj_in
        
        for field, value in update_data.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)
        
        await self.session.flush()
        await self.session.refresh(db_obj)
        
        logger.debug(
            "Updated record",
            model=self.model.__name__,
            id=getattr(db_obj, "id", None),
        )
        
        return db_obj
    
    async def delete(self, *, id: Any) -> Optional[ModelType]:
        """Delete record by ID.
        
        Args:
            id: Record ID
            
        Returns:
            Deleted model instance or None if not found
        """
        db_obj = await self.get(id)
        if db_obj:
            await self.session.delete(db_obj)
            await self.session.flush()
            
            logger.debug(
                "Deleted record",
                model=self.model.__name__,
                id=id,
            )
        
        return db_obj
    
    async def count(
        self, 
        filters: Optional[Dict[str, Any]] = None
    ) -> int:
        """Count records with optional filtering.
        
        Args:
            filters: Dictionary of field filters
            
        Returns:
            Number of matching records
        """
        query = select(func.count(self.model.id))
        
        # Apply filters
        if filters:
            conditions = []
            for field, value in filters.items():
                if hasattr(self.model, field):
                    if isinstance(value, list):
                        conditions.append(getattr(self.model, field).in_(value))
                    else:
                        conditions.append(getattr(self.model, field) == value)
            
            if conditions:
                query = query.where(and_(*conditions))
        
        result = await self.session.execute(query)
        return result.scalar() or 0
    
    async def exists(self, **filters: Any) -> bool:
        """Check if record exists with given filters.
        
        Args:
            **filters: Field filters
            
        Returns:
            True if record exists, False otherwise
        """
        conditions = []
        for field, value in filters.items():
            if hasattr(self.model, field):
                conditions.append(getattr(self.model, field) == value)
        
        if not conditions:
            return False
        
        query = select(self.model.id).where(and_(*conditions)).limit(1)
        result = await self.session.execute(query)
        return result.scalar() is not None
    
    async def bulk_create(
        self, 
        *, 
        objs_in: List[CreateSchemaType]
    ) -> List[ModelType]:
        """Create multiple records in bulk.
        
        Args:
            objs_in: List of creation schemas
            
        Returns:
            List of created model instances
        """
        db_objs = []
        
        for obj_in in objs_in:
            if hasattr(obj_in, "model_dump"):
                obj_data = obj_in.model_dump()
            elif hasattr(obj_in, "dict"):
                obj_data = obj_in.dict()
            else:
                obj_data = dict(obj_in) if not isinstance(obj_in, dict) else obj_in
            
            db_obj = self.model(**obj_data)
            db_objs.append(db_obj)
        
        self.session.add_all(db_objs)
        await self.session.flush()
        
        for db_obj in db_objs:
            await self.session.refresh(db_obj)
        
        logger.debug(
            "Bulk created records",
            model=self.model.__name__,
            count=len(db_objs),
        )
        
        return db_objs
    
    async def bulk_update(
        self,
        *,
        filters: Dict[str, Any],
        values: Dict[str, Any],
    ) -> int:
        """Update multiple records in bulk.
        
        Args:
            filters: Filters to select records to update
            values: Values to update
            
        Returns:
            Number of updated records
        """
        conditions = []
        for field, value in filters.items():
            if hasattr(self.model, field):
                if isinstance(value, list):
                    conditions.append(getattr(self.model, field).in_(value))
                else:
                    conditions.append(getattr(self.model, field) == value)
        
        if not conditions:
            return 0
        
        query = update(self.model).where(and_(*conditions)).values(**values)
        result = await self.session.execute(query)
        await self.session.flush()
        
        updated_count = result.rowcount or 0
        
        logger.debug(
            "Bulk updated records",
            model=self.model.__name__,
            count=updated_count,
        )
        
        return updated_count
    
    async def bulk_delete(
        self,
        *,
        filters: Dict[str, Any],
    ) -> int:
        """Delete multiple records in bulk.
        
        Args:
            filters: Filters to select records to delete
            
        Returns:
            Number of deleted records
        """
        conditions = []
        for field, value in filters.items():
            if hasattr(self.model, field):
                if isinstance(value, list):
                    conditions.append(getattr(self.model, field).in_(value))
                else:
                    conditions.append(getattr(self.model, field) == value)
        
        if not conditions:
            return 0
        
        query = delete(self.model).where(and_(*conditions))
        result = await self.session.execute(query)
        await self.session.flush()
        
        deleted_count = result.rowcount or 0
        
        logger.debug(
            "Bulk deleted records",
            model=self.model.__name__,
            count=deleted_count,
        )
        
        return deleted_count