"""
TrueVow VERIFY Service - FastAPI Application
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from pathlib import Path
from app.shared.sentry_init import init_sentry

from app.config import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info(f"Starting {settings.service_name} on port {settings.service_port}")
    logger.info(f"Environment: {settings.environment}")
    
    # Initialize database
    from app.database import init_db
    await init_db()
    
    yield
    
    # Shutdown
    from app.database import close_db
    await close_db()
    logger.info(f"Shutting down {settings.service_name}")


# Create FastAPI application
app = FastAPI(
    title="TrueVow VERIFY Service",
    description="Blockchain certificate verification service",
    version="1.0.0",
    lifespan=lifespan
)

# Initialize Sentry error tracking
init_sentry(app)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.service_name,
        "version": "1.0.0"
    }


# Import and include API routers
from app.api.v1.endpoints import certificates, public, web

# Certificate management endpoints (authenticated)
app.include_router(
    certificates.router,
    prefix="/api/v1",
    tags=["Certificates"]
)

# Public verification endpoints (no auth required)
app.include_router(
    public.router,
    prefix="/api/v1/public",
    tags=["Public Verification"]
)

# Web-based verification interface (professional UI for legal professionals)
# Serves at root level: verify.truevow.law/{certificate_ref}
app.include_router(
    web.router,
    prefix="",  # Root level
    tags=["Web Verification Interface"]
)

# Serve static files (CDN files for public access)
# This serves files from /certs/ directory for public downloads
static_path = Path(__file__).parent.parent / "public_storage"
certs_dir = static_path / "certs"
if certs_dir.exists():
    app.mount("/certs", StaticFiles(directory=str(certs_dir)), name="certs")
    logger.info(f"Serving static files from: {certs_dir}")
else:
    # Create directory if it doesn't exist
    certs_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/certs", StaticFiles(directory=str(certs_dir)), name="certs")
    logger.info(f"Created and serving static files from: {certs_dir}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.service_port,
        reload=settings.environment == "development"
    )
