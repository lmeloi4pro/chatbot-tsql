"""
Configuration management for the Chatbot T-SQL application.
Simplified configuration without BaseSettings for Windows compatibility.
"""

import secrets
from typing import List, Optional
from pydantic import BaseModel


class AppSettings(BaseModel):
    """Application settings."""

    name: str = "Chatbot T-SQL I4PRO"
    version: str = "1.0.0"
    description: str = "Analisador avançado de procedures T-SQL para desenvolvedores ERP seguros"


class ServerSettings(BaseModel):
    """Server settings."""

    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True
    reload: bool = True


class UploadSettings(BaseModel):
    """File upload settings."""

    max_file_size: int = 10 * 1024 * 1024  # 10MB
    allowed_extensions: List[str] = [".sql", ".txt"]
    upload_dir: str = "uploads"
    temp_dir: str = "temp"
    cleanup_interval: int = 3600  # 1 hour

    class Config:
        env_prefix = "UPLOAD_"


class OllamaSettings(BaseSettings):
    """Ollama AI settings."""

    base_url: str = "http://localhost:11434"
    model: str = "codellama:7b"
    timeout: int = 300  # 5 minutes
    max_tokens: int = 2048
    temperature: float = 0.1

    class Config:
        env_prefix = "OLLAMA_"


class AnalysisSettings(BaseSettings):
    """T-SQL analysis settings."""

    max_procedure_size: int = 5 * 1024 * 1024  # 5MB
    enable_semantic_analysis: bool = True
    enable_business_context: bool = True
    enable_performance_analysis: bool = True
    enable_security_analysis: bool = True

    insurance_patterns: List[str] = [
        "id_sinistro_tipo",
        "cd_status_sistema",
        "nr_fase",
        "t_regra",
        "t_regra_empresa",
        "@cd_retorno",
        "@nm_retorno"
    ]

    class Config:
        env_prefix = "ANALYSIS_"


class CacheSettings(BaseSettings):
    """Cache settings."""

    type: str = "redis"
    redis_url: str = "redis://localhost:6379"
    ttl: int = 3600
    max_memory: str = "100mb"

    class Config:
        env_prefix = "CACHE_"


class LoggingSettings(BaseSettings):
    """Logging settings."""

    level: str = "INFO"
    format: str = "json"
    file: str = "logs/chatbot.log"
    max_size: str = "10 MB"
    backup_count: int = 5

    class Config:
        env_prefix = "LOGGING_"


class MonitoringSettings(BaseSettings):
    """Monitoring settings."""

    enable_sentry: bool = False
    sentry_dsn: str = ""
    enable_metrics: bool = True
    metrics_port: int = 9090

    class Config:
        env_prefix = "MONITORING_"


class SecuritySettings(BaseSettings):
    """Security settings."""

    secret_key: str = secrets.token_urlsafe(32)
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    enable_rate_limiting: bool = True
    requests_per_minute: int = 60

    class Config:
        env_prefix = "SECURITY_"


class DatabaseSettings(BaseSettings):
    """Database settings."""

    url: str = "sqlite:///./chatbot.db"
    echo: bool = False

    class Config:
        env_prefix = "DATABASE_"


class APISettings(BaseSettings):
    """API settings."""

    prefix: str = "/api"
    enable_cors: bool = True
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    enable_docs: bool = True
    docs_url: str = "/docs"
    redoc_url: str = "/redoc"

    class Config:
        env_prefix = "API_"


class Settings(BaseSettings):
    """Main settings class that combines all settings."""

    app: AppSettings = AppSettings()
    server: ServerSettings = ServerSettings()
    upload: UploadSettings = UploadSettings()
    ollama: OllamaSettings = OllamaSettings()
    analysis: AnalysisSettings = AnalysisSettings()
    cache: CacheSettings = CacheSettings()
    logging: LoggingSettings = LoggingSettings()
    monitoring: MonitoringSettings = MonitoringSettings()
    security: SecuritySettings = SecuritySettings()
    database: DatabaseSettings = DatabaseSettings()
    api: APISettings = APISettings()

    class Config:
        env_file = "config.yaml"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Create global settings instance
settings = Settings()