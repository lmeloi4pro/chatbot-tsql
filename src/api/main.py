"""
Chatbot T-SQL - Analisador Avançado de Procedures T-SQL
Main application file with FastAPI
"""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import structlog
from pathlib import Path

from ..core.config_simple import settings
from ..core.logging_config import setup_logging
from .routes import api_router

# Configure structured logging
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Lifespan context manager for FastAPI application.
    Handles startup and shutdown events.
    """
    # Startup
    logger.info("Starting Chatbot T-SQL application",
                version=settings.app.version,
                environment=settings.server.debug and "development" or "production")

    # Initialize services
    try:
        # Here we would initialize database connections, cache, etc.
        logger.info("Services initialized successfully")
    except Exception as e:
        logger.error("Failed to initialize services", error=str(e))
        raise

    yield

    # Shutdown
    logger.info("Shutting down Chatbot T-SQL application")

    # Cleanup tasks
    try:
        # Here we would cleanup connections, temporary files, etc.
        logger.info("Cleanup completed successfully")
    except Exception as e:
        logger.error("Error during cleanup", error=str(e))


def create_application() -> FastAPI:
    """
    Create and configure the FastAPI application.
    """
    # Setup logging
    setup_logging()

    # Create FastAPI application
    app = FastAPI(
        title=settings.app.name,
        description=settings.app.description,
        version=settings.app.version,
        openapi_url=f"{settings.api.prefix}/openapi.json",
        docs_url=settings.api.docs_url if settings.api.enable_docs else None,
        redoc_url=settings.api.redoc_url if settings.api.enable_docs else None,
        lifespan=lifespan,
    )

    # Set up CORS
    if settings.api.enable_cors:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.api.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # Add trusted host middleware for security
    if not settings.server.debug:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=["*"]  # Configure this properly in production
        )

    # Include API routes
    app.include_router(api_router, prefix=settings.api.prefix)

    # Add exception handlers
    from .routes import get_exception_handlers
    exception_handlers = get_exception_handlers()

    for exc_type, handler in exception_handlers.items():
        app.add_exception_handler(exc_type, handler)

    # Mount static files
    static_dir = Path("static")
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    # Setup Jinja2 templates
    templates = Jinja2Templates(directory="templates")

    # Root route for web interface
    @app.get("/", response_class=HTMLResponse, tags=["UI"])
    async def index(request: Request):
        """Serve the main web interface."""
        return templates.TemplateResponse("index.html", {"request": request})

    # Add health check endpoint
    @app.get("/health", tags=["Health"])
    async def health_check():
        """Health check endpoint for monitoring."""
        return {
            "status": "healthy",
            "service": settings.app.name,
            "version": settings.app.version
        }

    return app


# Create the application instance
app = create_application()


if __name__ == "__main__":
    import uvicorn

    logger.info("Starting server with uvicorn",
                host=settings.server.host,
                port=settings.server.port)

    uvicorn.run(
        "src.api.main:app",
        host=settings.server.host,
        port=settings.server.port,
        reload=settings.server.reload,
        log_level=settings.logging.level.lower(),
        access_log=True,
    )