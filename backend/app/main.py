import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.logger import logger
from app.db import Base, engine
from app.api.endpoints import router as api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles startup database table initialization and shutdown resource cleanup.
    """
    logger.info("Starting up FastAPI Retail Analytics Application...")
    try:
        # Create database tables if they do not exist
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized successfully.")
    except Exception as e:
        logger.error(f"Error initializing database tables: {e}", exc_info=True)
        raise e
        
    yield
    
    logger.info("Shutting down FastAPI Retail Analytics Application...")

# Initialize FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="Backend API for retail CCTV person detection, track classification, and anomaly analytics",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS for dashboard frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins in development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Router
app.include_router(api_router, prefix="/api")

if __name__ == "__main__":
    logger.info(f"Running FastAPI application locally on {settings.HOST}:{settings.PORT}")
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
