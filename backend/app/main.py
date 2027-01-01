"""
Signify Backend - FastAPI application for video transcription and key phrase extraction.
"""
import os
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from .routes import router
from .sign_review import router as sign_review_router

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Signify API",
    description="Video transcription and key phrase extraction for sign language translation",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router, prefix="/api")
app.include_router(sign_review_router, prefix="/api")

# Create storage directory on startup
@app.on_event("startup")
async def startup_event():
    storage_dir = Path(os.getenv("STORAGE_DIR", "./data"))
    storage_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Storage directory: {storage_dir.absolute()}")
    logger.info("Signify backend started successfully")


@app.get("/")
async def root():
    return {
        "message": "Signify API",
        "version": "1.0.0",
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=True
    )
