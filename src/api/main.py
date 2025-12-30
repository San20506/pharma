"""
Pharma AI - FastAPI Application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .routes import auth, detection, batches, reports


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Enterprise pharmaceutical quality monitoring and counterfeit detection API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "docs": "/docs"
    }


# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(detection.router, prefix="/api/v1/detection", tags=["Detection"])
app.include_router(batches.router, prefix="/api/v1/batches", tags=["Batches"])
app.include_router(reports.router, prefix="/api/v1/reports", tags=["Reports"])
