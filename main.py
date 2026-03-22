"""
Pillora - Pharmacy Management AI System

Main application entry point.
"""

import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from config import config
from services.supabase_client import supabase_service
from services.whatsapp import whatsapp_service
from services.scheduler import PilloraScheduler
from webhooks.whatsapp_webhook import router as whatsapp_router
from webhooks.voice_webhook import router as voice_router
from dashboard.routes import router as dashboard_router

# Configure logging
log_file = Path("pillora.log")
logging.basicConfig(
    level=logging.DEBUG if config.is_development else logging.INFO,
    format="[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown.
    """
    global scheduler
    
    # Startup
    logger.info("Pillora is starting up...")
    
    try:
        # Initialize scheduler
        scheduler = PilloraScheduler(supabase_service, whatsapp_service)
        scheduler.start()
        logger.info("Scheduler started successfully")
        
        # Send startup notification to pharmacist
        try:
            whatsapp_service.send_message(
                whatsapp_service.pharmacist_number,
                """✅ Pillora system started successfully.

All agents are now active:
💊 Order Management
✅ Order Verification
🚚 Delivery Tracking
💉 Adherence Monitoring
📦 Inventory Management
🏥 Appointment Booking
📞 Voice Calls

Welcome to Pillora Pharmacy! 🙏"""
            )
            logger.info("Startup notification sent to pharmacist")
        except Exception as e:
            logger.warning(f"Could not send startup notification: {e}")
        
    except Exception as e:
        logger.error(f"Error during startup: {e}")
    
    yield
    
    # Shutdown
    logger.info("Pillora is shutting down...")
    
    if scheduler:
        try:
            scheduler.stop()
            logger.info("Scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping scheduler: {e}")


# Create FastAPI app
app = FastAPI(
    title="Pillora Pharmacy AI",
    description="Agentic pharmacy management system for Pillora Pharmacy in Nepal",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware - allow all origins (restrict in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(whatsapp_router, tags=["whatsapp"])
app.include_router(voice_router, tags=["voice"])
app.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])

# Mount static files for dashboard
static_dir = Path(__file__).parent / "dashboard" / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


# Root redirect to dashboard
@app.get("/")
async def root():
    """Redirect root to dashboard."""
    return RedirectResponse(url="/dashboard/")


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "ok",
        "pharmacy": "Pillora",
        "agents": [
            "order",
            "verification", 
            "delivery",
            "adherence",
            "inventory",
            "appointment",
            "voice"
        ],
        "scheduler": "running" if scheduler and scheduler.scheduler.running else "stopped"
    }


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    # Don't expose stack traces in production
    if config.is_production:
        return {"error": "Internal server error"}, 500
    else:
        return {"error": str(exc)}, 500


# Run the application
if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting Pillora in {config.environment} mode")
    logger.info(f"Supabase: {config.supabase_url}")
    logger.info(f"Twilio: {config.twilio_whatsapp_number}")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=config.is_development,
        log_level="info"
    )
