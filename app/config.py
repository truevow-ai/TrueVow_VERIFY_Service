"""
TrueVow VERIFY Service - Configuration
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Service Configuration
    service_name: str = "verify-service"
    service_port: int = 8004
    environment: str = "development"
    
    # Database (Per-Tenant Databases)
    # VERIFY service routes to per-tenant databases (same as Tenant App)
    # Certificates are stored in 'verify' schema within each tenant's database
    # Database URL template: Will be constructed per-tenant at runtime
    # Base connection string for constructing tenant-specific URLs
    database_url: Optional[str] = None
    tenant_database_url_template: Optional[str] = None  # e.g., postgresql+asyncpg://user:pass@host:5432/{tenant_db}
    database_pool_size: int = 10
    database_max_overflow: int = 20
    
    # SaaS Admin Database (for certificate lookup if needed)
    # Optional: Can store lightweight lookup table for public verification
    saas_admin_database_url: Optional[str] = None

    # SaaS Admin API (for behavioral event emitting)
    SAAS_ADMINISTRATION_SERVICE_URL: str = "http://localhost:3001"
    SAAS_ADMINISTRATION_SERVICE_API_KEY: Optional[str] = None
    
    # SaaS Admin Integration
    saas_admin_api_url: str = "http://localhost:3000/api"
    saas_admin_api_key: Optional[str] = None
    
    # OpenTimestamps Configuration
    opentimestamps_server: str = "https://alice.btc.calendar.opentimestamps.org"
    opentimestamps_timeout: int = 30
    
    # Public Verification
    public_verification_base_url: str = "https://verify.truevow.law"
    allowed_origins: list[str] = ["http://localhost:3000", "https://truevow.law"]
    
    # Public Storage (CDN) Configuration
    # Files are uploaded to CDN/public storage for public verification (no database queries)
    public_storage_type: str = "local"  # 'cdn', 's3', 'local' (for development)
    cdn_base_url: str = "https://verify.truevow.law"  # CDN base URL for public files
    public_storage_local_path: str = "./public_storage"  # Local path for development
    # S3/CDN credentials (if using S3/CDN)
    # aws_access_key_id: Optional[str] = None
    # aws_secret_access_key: Optional[str] = None
    # s3_bucket: Optional[str] = None
    
    # Logging
    log_level: str = "INFO"
    log_format: str = "json"
    
    class Config:
        env_file = ".env.local"  # Use .env.local (primary)
        case_sensitive = False


# Global settings instance
settings = Settings()
