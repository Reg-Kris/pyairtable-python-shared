"""Application settings using pydantic-settings."""

import secrets
from functools import lru_cache
from typing import Any, Dict, List, Optional

from pydantic import Field, PostgresDsn, RedisDsn, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Database configuration."""
    
    url: PostgresDsn = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/pyairtable",
        description="Database URL with async driver"
    )
    echo: bool = Field(default=False, description="Echo SQL queries")
    pool_size: int = Field(default=5, description="Connection pool size")
    max_overflow: int = Field(default=10, description="Max connection overflow")
    pool_timeout: int = Field(default=30, description="Pool timeout in seconds")
    pool_recycle: int = Field(default=3600, description="Pool recycle time in seconds")

    model_config = SettingsConfigDict(
        env_prefix="DATABASE_",
        case_sensitive=False
    )


class CacheSettings(BaseSettings):
    """Cache (Redis) configuration."""
    
    url: RedisDsn = Field(
        default="redis://localhost:6379/0",
        description="Redis URL"
    )
    encoding: str = Field(default="utf-8", description="Redis encoding")
    decode_responses: bool = Field(default=True, description="Decode responses")
    max_connections: int = Field(default=10, description="Max connections in pool")
    socket_timeout: int = Field(default=5, description="Socket timeout in seconds")
    socket_connect_timeout: int = Field(
        default=5, 
        description="Socket connect timeout in seconds"
    )
    retry_on_timeout: bool = Field(default=True, description="Retry on timeout")
    health_check_interval: int = Field(
        default=30, 
        description="Health check interval in seconds"
    )

    model_config = SettingsConfigDict(
        env_prefix="REDIS_",
        case_sensitive=False
    )


class SecuritySettings(BaseSettings):
    """Security configuration."""
    
    secret_key: str = Field(
        default_factory=lambda: secrets.token_urlsafe(32),
        description="Secret key for encryption"
    )
    algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(
        default=30, 
        description="Access token expiration in minutes"
    )
    refresh_token_expire_days: int = Field(
        default=7, 
        description="Refresh token expiration in days"
    )
    password_min_length: int = Field(default=8, description="Minimum password length")
    bcrypt_rounds: int = Field(default=12, description="Bcrypt rounds")

    model_config = SettingsConfigDict(
        env_prefix="SECURITY_",
        case_sensitive=False
    )


class LoggingSettings(BaseSettings):
    """Logging configuration."""
    
    level: str = Field(default="INFO", description="Log level")
    format: str = Field(default="json", description="Log format (json or console)")
    show_values: bool = Field(default=False, description="Show sensitive values in logs")
    
    # Structured logging fields
    service_name: str = Field(default="pyairtable-service", description="Service name")
    service_version: str = Field(default="0.1.0", description="Service version")
    environment: str = Field(default="development", description="Environment")

    model_config = SettingsConfigDict(
        env_prefix="LOG_",
        case_sensitive=False
    )

    @validator("level")
    def validate_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level. Must be one of: {valid_levels}")
        return v.upper()

    @validator("format")
    def validate_format(cls, v: str) -> str:
        """Validate log format."""
        valid_formats = ["json", "console"]
        if v.lower() not in valid_formats:
            raise ValueError(f"Invalid log format. Must be one of: {valid_formats}")
        return v.lower()


class MetricsSettings(BaseSettings):
    """Metrics configuration."""
    
    enabled: bool = Field(default=True, description="Enable metrics collection")
    endpoint: str = Field(default="/metrics", description="Metrics endpoint")
    namespace: str = Field(default="pyairtable", description="Metrics namespace")
    subsystem: str = Field(default="", description="Metrics subsystem")
    
    # Histogram buckets for response time metrics
    response_time_buckets: List[float] = Field(
        default=[0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0],
        description="Response time histogram buckets"
    )

    model_config = SettingsConfigDict(
        env_prefix="METRICS_",
        case_sensitive=False
    )


class RateLimitingSettings(BaseSettings):
    """Rate limiting configuration."""
    
    enabled: bool = Field(default=True, description="Enable rate limiting")
    requests_per_minute: int = Field(default=100, description="Requests per minute")
    requests_per_hour: int = Field(default=1000, description="Requests per hour")
    requests_per_day: int = Field(default=10000, description="Requests per day")
    
    # Sliding window configuration
    window_size: int = Field(default=60, description="Window size in seconds")
    
    # Rate limit headers
    include_headers: bool = Field(default=True, description="Include rate limit headers")

    model_config = SettingsConfigDict(
        env_prefix="RATE_LIMIT_",
        case_sensitive=False
    )


class KafkaSettings(BaseSettings):
    """Kafka configuration."""
    
    bootstrap_servers: List[str] = Field(
        default=["localhost:9092"],
        description="Kafka bootstrap servers"
    )
    security_protocol: str = Field(default="PLAINTEXT", description="Security protocol")
    sasl_mechanism: Optional[str] = Field(default=None, description="SASL mechanism")
    sasl_username: Optional[str] = Field(default=None, description="SASL username")
    sasl_password: Optional[str] = Field(default=None, description="SASL password")
    
    # Producer settings
    producer_acks: str = Field(default="all", description="Producer acknowledgments")
    producer_retries: int = Field(default=3, description="Producer retries")
    producer_batch_size: int = Field(default=16384, description="Producer batch size")
    producer_linger_ms: int = Field(default=10, description="Producer linger time")
    
    # Consumer settings
    consumer_group_id: str = Field(
        default="pyairtable-consumer-group",
        description="Consumer group ID"
    )
    consumer_auto_offset_reset: str = Field(
        default="earliest", 
        description="Consumer auto offset reset"
    )
    consumer_enable_auto_commit: bool = Field(
        default=True, 
        description="Consumer auto commit"
    )

    model_config = SettingsConfigDict(
        env_prefix="KAFKA_",
        case_sensitive=False
    )


class ServiceDiscoverySettings(BaseSettings):
    """Service discovery configuration."""
    
    enabled: bool = Field(default=True, description="Enable service discovery")
    
    # Go services configuration
    auth_service_url: str = Field(
        default="http://auth-service:8080",
        description="Auth service URL"
    )
    permission_service_url: str = Field(
        default="http://permission-service:8080",
        description="Permission service URL"
    )
    tenant_service_url: str = Field(
        default="http://tenant-service:8080",
        description="Tenant service URL"
    )
    workspace_service_url: str = Field(
        default="http://workspace-service:8080",
        description="Workspace service URL"
    )
    notification_service_url: str = Field(
        default="http://notification-service:8080",
        description="Notification service URL"
    )
    webhook_service_url: str = Field(
        default="http://webhook-service:8080",
        description="Webhook service URL"
    )
    file_service_url: str = Field(
        default="http://file-service:8080",
        description="File service URL"
    )
    
    # HTTP client settings
    timeout: int = Field(default=30, description="HTTP timeout in seconds")
    max_retries: int = Field(default=3, description="Max HTTP retries")
    retry_delay: float = Field(default=1.0, description="Retry delay in seconds")

    model_config = SettingsConfigDict(
        env_prefix="SERVICE_",
        case_sensitive=False
    )


class HealthCheckSettings(BaseSettings):
    """Health check configuration."""
    
    enabled: bool = Field(default=True, description="Enable health checks")
    endpoint: str = Field(default="/health", description="Health check endpoint")
    
    # Check intervals
    database_check_enabled: bool = Field(
        default=True, 
        description="Enable database health check"
    )
    cache_check_enabled: bool = Field(
        default=True, 
        description="Enable cache health check"
    )
    kafka_check_enabled: bool = Field(
        default=True, 
        description="Enable Kafka health check"
    )
    
    # Timeouts
    check_timeout: int = Field(default=5, description="Health check timeout in seconds")

    model_config = SettingsConfigDict(
        env_prefix="HEALTH_",
        case_sensitive=False
    )


class Settings(BaseSettings):
    """Main application settings."""
    
    # Application info
    app_name: str = Field(default="PyAirtable Service", description="Application name")
    app_version: str = Field(default="0.1.0", description="Application version")
    debug: bool = Field(default=False, description="Debug mode")
    environment: str = Field(default="development", description="Environment")
    
    # API settings
    api_v1_prefix: str = Field(default="/api/v1", description="API v1 prefix")
    docs_url: str = Field(default="/docs", description="OpenAPI docs URL")
    redoc_url: str = Field(default="/redoc", description="ReDoc URL")
    openapi_url: str = Field(default="/openapi.json", description="OpenAPI JSON URL")
    
    # CORS settings
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080"],
        description="CORS allowed origins"
    )
    cors_credentials: bool = Field(default=True, description="CORS allow credentials")
    cors_methods: List[str] = Field(
        default=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        description="CORS allowed methods"
    )
    cors_headers: List[str] = Field(
        default=["*"],
        description="CORS allowed headers"
    )
    
    # Nested settings
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    cache: CacheSettings = Field(default_factory=CacheSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    metrics: MetricsSettings = Field(default_factory=MetricsSettings)
    rate_limiting: RateLimitingSettings = Field(default_factory=RateLimitingSettings)
    kafka: KafkaSettings = Field(default_factory=KafkaSettings)
    service_discovery: ServiceDiscoverySettings = Field(
        default_factory=ServiceDiscoverySettings
    )
    health_check: HealthCheckSettings = Field(default_factory=HealthCheckSettings)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    @validator("environment")
    def validate_environment(cls, v: str) -> str:
        """Validate environment."""
        valid_environments = ["development", "staging", "production", "testing"]
        if v.lower() not in valid_environments:
            raise ValueError(
                f"Invalid environment. Must be one of: {valid_environments}"
            )
        return v.lower()

    def model_dump_safe(self) -> Dict[str, Any]:
        """Dump model excluding sensitive fields."""
        data = self.model_dump()
        
        # Remove sensitive fields
        if "security" in data and isinstance(data["security"], dict):
            data["security"].pop("secret_key", None)
        
        if "cache" in data and isinstance(data["cache"], dict):
            # Remove password from Redis URL if present
            url = data["cache"]["url"]
            if isinstance(url, str) and "@" in url:
                data["cache"]["url"] = url.split("@")[-1]
        
        if "database" in data and isinstance(data["database"], dict):
            # Remove password from database URL if present
            url = data["database"]["url"]
            if isinstance(url, str) and "@" in url:
                parts = str(url).split("@")
                if len(parts) > 1:
                    data["database"]["url"] = f"{parts[0].split(':')[0]}://***@{parts[1]}"
        
        if "kafka" in data and isinstance(data["kafka"], dict):
            data["kafka"].pop("sasl_password", None)
        
        return data


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()