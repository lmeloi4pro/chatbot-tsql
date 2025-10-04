"""
Simple configuration for the Chatbot T-SQL application.
Windows-compatible configuration without complex dependencies.
"""

from typing import List


class Settings:
    """Simple configuration settings."""

    def __init__(self):
        # Application settings
        self.app = AppSettings()
        self.server = ServerSettings()
        self.upload = UploadSettings()
        self.ollama = OllamaSettings()
        self.analysis = AnalysisSettings()

        # Cache settings
        self.cache = CacheSettings()
        self.logging = LoggingSettings()
        self.monitoring = MonitoringSettings()
        self.security = SecuritySettings()
        self.database = DatabaseSettings()
        self.api = APISettings()


class AppSettings:
    """Application settings."""

    def __init__(self):
        self.name = "Chatbot T-SQL I4PRO"
        self.version = "1.0.0"
        self.description = "Analisador avançado de procedures T-SQL para desenvolvedores ERP seguros"


class ServerSettings:
    """Server settings."""

    def __init__(self):
        self.host = "0.0.0.0"
        self.port = 8000
        self.debug = True
        self.reload = True


class UploadSettings:
    """File upload settings."""

    def __init__(self):
        self.max_file_size = 10 * 1024 * 1024  # 10MB
        self.allowed_extensions = [".sql", ".txt"]
        self.upload_dir = "uploads"
        self.temp_dir = "temp"
        self.cleanup_interval = 3600  # 1 hour


class OllamaSettings:
    """Ollama AI settings."""

    def __init__(self):
        self.base_url = "http://localhost:11434"
        self.model = "codellama:7b"
        self.timeout = 300  # 5 minutes
        self.max_tokens = 2048
        self.temperature = 0.1


class AnalysisSettings:
    """T-SQL analysis settings."""

    def __init__(self):
        self.max_procedure_size = 5 * 1024 * 1024  # 5MB
        self.enable_semantic_analysis = True
        self.enable_business_context = True
        self.enable_performance_analysis = True
        self.enable_security_analysis = True

        self.insurance_patterns = [
            "id_sinistro_tipo",
            "cd_status_sistema",
            "nr_fase",
            "t_regra",
            "t_regra_empresa",
            "@cd_retorno",
            "@nm_retorno"
        ]


class CacheSettings:
    """Cache settings."""

    def __init__(self):
        self.type = "redis"
        self.redis_url = "redis://localhost:6379"
        self.ttl = 3600
        self.max_memory = "100mb"


class LoggingSettings:
    """Logging settings."""

    def __init__(self):
        self.level = "INFO"
        self.format = "json"
        self.file = "logs/chatbot.log"
        self.max_size = "10 MB"
        self.backup_count = 5


class MonitoringSettings:
    """Monitoring settings."""

    def __init__(self):
        self.enable_sentry = False
        self.sentry_dsn = ""
        self.enable_metrics = True
        self.metrics_port = 9090


class SecuritySettings:
    """Security settings."""

    def __init__(self):
        import secrets
        self.secret_key = secrets.token_urlsafe(32)
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 30
        self.enable_rate_limiting = True
        self.requests_per_minute = 60


class DatabaseSettings:
    """Database settings."""

    def __init__(self):
        self.url = "sqlite:///./chatbot.db"
        self.echo = False


class APISettings:
    """API settings."""

    def __init__(self):
        self.prefix = "/api"
        self.enable_cors = True
        self.cors_origins = ["http://localhost:3000", "http://localhost:8000"]
        self.enable_docs = True
        self.docs_url = "/docs"
        self.redoc_url = "/redoc"


# Create global settings instance
settings = Settings()