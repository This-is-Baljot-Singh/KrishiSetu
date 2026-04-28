"""
Main FastAPI application entry point for KrishiSetu.

Initializes the FastAPI application with middleware, routers, and startup/shutdown events.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.responses import JSONResponse

from app.api import agent_coordination, orchestration, approval
from app.core.config import get_settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application startup and shutdown events.

    Args:
        app: FastAPI application instance.

    Yields:
        None: Control flow during application runtime.
    """
    # Startup
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"GCP Project: {settings.gcp_project_id}, Region: {settings.gcp_region}")

    yield

    # Shutdown
    logger.info(f"Shutting down {settings.app_name}")


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        FastAPI: Configured FastAPI application instance.
    """
    app = FastAPI(
        title=settings.app_name,
        description="Multi-Agent System for Agricultural Intelligence",
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )

    # Include routers
    app.include_router(orchestration.router)
    app.include_router(agent_coordination.router)
    app.include_router(approval.router)

    # Health check endpoint
    @app.get(
        "/health",
        status_code=status.HTTP_200_OK,
        tags=["health"],
        summary="Health check endpoint",
        description="Returns the health status of the application and its dependencies.",
    )
    async def health_check() -> JSONResponse:
        """
        Health check endpoint for monitoring and load balancers.

        Returns:
            JSONResponse: Health status object with application metadata.
        """
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "healthy",
                "version": settings.app_version,
                "app": settings.app_name,
                "environment": "production" if not settings.debug else "development",
            },
        )

    # Root endpoint
    @app.get(
        "/",
        tags=["root"],
        summary="Root endpoint",
        description="Welcome endpoint providing API information.",
    )
    async def root() -> dict:
        """
        Root endpoint providing API information.

        Returns:
            dict: Welcome message and API information.
        """
        return {
            "message": f"Welcome to {settings.app_name}",
            "version": settings.app_version,
            "api_docs": "/docs",
            "health_check": "/health",
        }

    return app


# Create the FastAPI application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
