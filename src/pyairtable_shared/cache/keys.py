"""Cache key builder utilities."""

from typing import Any, List, Optional


class CacheKeyBuilder:
    """Builder for constructing cache keys."""
    
    def __init__(self, separator: str = ":") -> None:
        """Initialize key builder.
        
        Args:
            separator: Separator between key components
        """
        self.separator = separator
        self.components: List[str] = []
    
    def add_prefix(self, prefix: str) -> "CacheKeyBuilder":
        """Add prefix to cache key.
        
        Args:
            prefix: Key prefix
            
        Returns:
            Self for method chaining
        """
        if prefix:
            self.components.insert(0, str(prefix))
        return self
    
    def add_component(self, component: Any) -> "CacheKeyBuilder":
        """Add component to cache key.
        
        Args:
            component: Key component
            
        Returns:
            Self for method chaining
        """
        if component is not None:
            self.components.append(str(component))
        return self
    
    def add_user_id(self, user_id: str) -> "CacheKeyBuilder":
        """Add user ID component.
        
        Args:
            user_id: User ID
            
        Returns:
            Self for method chaining
        """
        return self.add_component(f"user:{user_id}")
    
    def add_tenant_id(self, tenant_id: str) -> "CacheKeyBuilder":
        """Add tenant ID component.
        
        Args:
            tenant_id: Tenant ID
            
        Returns:
            Self for method chaining
        """
        return self.add_component(f"tenant:{tenant_id}")
    
    def add_workspace_id(self, workspace_id: str) -> "CacheKeyBuilder":
        """Add workspace ID component.
        
        Args:
            workspace_id: Workspace ID
            
        Returns:
            Self for method chaining
        """
        return self.add_component(f"workspace:{workspace_id}")
    
    def add_timestamp(self, timestamp: int) -> "CacheKeyBuilder":
        """Add timestamp component.
        
        Args:
            timestamp: Unix timestamp
            
        Returns:
            Self for method chaining
        """
        return self.add_component(f"ts:{timestamp}")
    
    def add_version(self, version: str) -> "CacheKeyBuilder":
        """Add version component.
        
        Args:
            version: Version string
            
        Returns:
            Self for method chaining
        """
        return self.add_component(f"v:{version}")
    
    def build(self) -> str:
        """Build the cache key.
        
        Returns:
            Constructed cache key
        """
        if not self.components:
            raise ValueError("Cache key cannot be empty")
        
        return self.separator.join(self.components)
    
    def clear(self) -> "CacheKeyBuilder":
        """Clear all components.
        
        Returns:
            Self for method chaining
        """
        self.components.clear()
        return self
    
    @classmethod
    def user_cache_key(
        cls, 
        user_id: str, 
        key_type: str, 
        *components: Any
    ) -> str:
        """Build user-scoped cache key.
        
        Args:
            user_id: User ID
            key_type: Type of cached data
            *components: Additional key components
            
        Returns:
            User-scoped cache key
        """
        builder = cls().add_user_id(user_id).add_component(key_type)
        for component in components:
            builder.add_component(component)
        return builder.build()
    
    @classmethod
    def tenant_cache_key(
        cls, 
        tenant_id: str, 
        key_type: str, 
        *components: Any
    ) -> str:
        """Build tenant-scoped cache key.
        
        Args:
            tenant_id: Tenant ID
            key_type: Type of cached data
            *components: Additional key components
            
        Returns:
            Tenant-scoped cache key
        """
        builder = cls().add_tenant_id(tenant_id).add_component(key_type)
        for component in components:
            builder.add_component(component)
        return builder.build()
    
    @classmethod
    def workspace_cache_key(
        cls, 
        workspace_id: str, 
        key_type: str, 
        *components: Any
    ) -> str:
        """Build workspace-scoped cache key.
        
        Args:
            workspace_id: Workspace ID
            key_type: Type of cached data
            *components: Additional key components
            
        Returns:
            Workspace-scoped cache key
        """
        builder = cls().add_workspace_id(workspace_id).add_component(key_type)
        for component in components:
            builder.add_component(component)
        return builder.build()
    
    @classmethod
    def session_cache_key(cls, session_id: str, *components: Any) -> str:
        """Build session-scoped cache key.
        
        Args:
            session_id: Session ID
            *components: Additional key components
            
        Returns:
            Session-scoped cache key
        """
        builder = cls().add_component("session").add_component(session_id)
        for component in components:
            builder.add_component(component)
        return builder.build()
    
    @classmethod
    def rate_limit_key(
        cls, 
        identifier: str, 
        window: str, 
        endpoint: Optional[str] = None
    ) -> str:
        """Build rate limiting cache key.
        
        Args:
            identifier: Rate limit identifier (user_id, IP, etc.)
            window: Time window (e.g., "1m", "1h", "1d")
            endpoint: API endpoint (optional)
            
        Returns:
            Rate limiting cache key
        """
        builder = cls().add_component("rate_limit").add_component(identifier).add_component(window)
        if endpoint:
            builder.add_component(endpoint)
        return builder.build()
    
    @classmethod
    def lock_key(cls, resource_type: str, resource_id: str) -> str:
        """Build distributed lock cache key.
        
        Args:
            resource_type: Type of resource being locked
            resource_id: ID of resource being locked
            
        Returns:
            Lock cache key
        """
        return cls().add_component("lock").add_component(resource_type).add_component(resource_id).build()