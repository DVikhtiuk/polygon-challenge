from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from app.database import async_engine
from app.settings import settings
from app.api.v1.endpoints.fields import router as api_router

settings.setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """
    Manage application lifespan events.

    Startup:
    - Log application start

    Shutdown:
    - Close database connections
    """
    # Startup
    logger.info("Starting Polygon API...")
    logger.info(f"Database: {settings.database_url.split('@')[-1]}")
    logger.info("Application ready to accept requests")

    yield

    # Shutdown
    logger.info("Shutting down application...")
    await async_engine.dispose()
    logger.info("Database connections closed")
    logger.info("Goodbye!")


# FastAPI application
app = FastAPI(
    title="Polygon API",
    description="API for polygon challenge",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(
    api_router,
    prefix="/api",
)


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Polygon API",
        "version": "1.0.0",
    }


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Polygon API - Fields Management",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True,
    )
