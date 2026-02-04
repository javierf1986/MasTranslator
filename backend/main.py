"""
MasTranslator Backend Application
Main FastAPI application entry point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
import os
import sys

# Add project root to path if not already there
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.api import routes
from backend.utils.config import settings
from backend.utils.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    # Startup
    logger.info("Starting MasTranslator...")
    
    # Create necessary directories
    for directory in [settings.upload_dir, settings.output_dir, settings.temp_dir, "logs"]:
        os.makedirs(directory, exist_ok=True)
        logger.info(f"Ensured directory exists: {directory}")
    
    # Test Ollama connection
    from backend.services.llm_service import LLMService
    llm_service = LLMService()
    try:
        await llm_service.health_check()
        logger.info("Ollama connection successful")
    except Exception as e:
        logger.warning(f"Ollama connection failed: {e}")
        logger.warning("Please ensure Ollama is running: ollama serve")
    
    logger.info("MasTranslator started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down MasTranslator...")


# Create FastAPI app
app = FastAPI(
    title="MasTranslator API",
    description="AI-powered document translation with local LLM",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
if os.path.exists(settings.output_dir):
    app.mount("/outputs", StaticFiles(directory=settings.output_dir), name="outputs")

# Include API routes
app.include_router(routes.router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "MasTranslator API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    from backend.services.llm_service import LLMService
    
    health_status = {
        "status": "healthy",
        "services": {}
    }
    
    # Check Ollama
    try:
        llm_service = LLMService()
        await llm_service.health_check()
        health_status["services"]["ollama"] = "connected"
    except Exception as e:
        health_status["services"]["ollama"] = f"error: {str(e)}"
        health_status["status"] = "degraded"
    
    return health_status


if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
