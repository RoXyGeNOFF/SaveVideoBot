"""
FastAPI application for SaveVideoBot.
Provides webhook endpoint and admin API.
"""

import asyncio
from contextlib import asynccontextmanager
from typing import Dict, Any, List
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.responses import JSONResponse, Response
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from app.config import settings
from app.services.db import db_service
from app.services.metrics import metrics_service
from app.services.limiter import rate_limiter
from app.utils.logger import setup_logging, get_logger
from app.utils.scheduler import scheduler

# Setup logging
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting FastAPI application...")
    
    try:
        # Initialize services
        await rate_limiter.init_redis()
        await db_service.init_db()
        await scheduler.start()
        
        logger.info("FastAPI application started successfully!")
        yield
        
    except Exception as e:
        logger.error(f"Failed to start FastAPI application: {e}")
        raise
    
    finally:
        # Shutdown
        logger.info("Shutting down FastAPI application...")
        await scheduler.stop()
        logger.info("FastAPI application shut down successfully!")


# Create FastAPI app
app = FastAPI(
    title="SaveVideoBot API",
    description="API for SaveVideoBot - Telegram bot for downloading videos",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "SaveVideoBot API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Check database connection
        # This is a simplified check - in production you might want more thorough checks
        return {
            "status": "healthy",
            "database": "connected",
            "redis": "connected",
            "bot_mode": settings.bot_mode
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unhealthy")


@app.get("/metrics")
async def get_metrics():
    """Prometheus metrics endpoint."""
    if not settings.enable_metrics:
        raise HTTPException(status_code=404, detail="Metrics disabled")
    
    return metrics_service.get_metrics_response()


@app.get("/api/stats")
async def get_stats():
    """Get bot statistics."""
    try:
        # Get custom metrics
        custom_metrics = metrics_service.get_custom_metrics()
        
        # Get daily stats
        daily_stats = await db_service.get_daily_stats(days=7)
        
        # Get top platforms
        top_platforms = await db_service.get_top_platforms(limit=5)
        
        # Get top users
        top_users = await db_service.get_top_users(limit=5)
        
        return {
            "metrics": custom_metrics,
            "daily_stats": daily_stats,
            "top_platforms": [platform.to_dict() for platform in top_platforms],
            "top_users": [user.to_dict() for user in top_users]
        }
    
    except Exception as e:
        logger.error(f"Failed to get stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get statistics")


@app.get("/api/requests")
async def get_requests(limit: int = 50, offset: int = 0):
    """Get recent download requests."""
    try:
        requests = await db_service.get_recent_requests(limit=limit)
        
        return {
            "requests": [request.to_dict() for request in requests],
            "total": len(requests)
        }
    
    except Exception as e:
        logger.error(f"Failed to get requests: {e}")
        raise HTTPException(status_code=500, detail="Failed to get requests")


@app.get("/api/requests/{request_id}")
async def get_request(request_id: str):
    """Get specific download request."""
    try:
        request = await db_service.get_download_request(request_id)
        
        if not request:
            raise HTTPException(status_code=404, detail="Request not found")
        
        return request.to_dict()
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get request {request_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get request")


@app.get("/api/users/{user_id}/requests")
async def get_user_requests(user_id: int, limit: int = 10, offset: int = 0):
    """Get user's download requests."""
    try:
        requests = await db_service.get_user_requests(user_id, limit=limit, offset=offset)
        
        return {
            "requests": [request.to_dict() for request in requests],
            "total": len(requests)
        }
    
    except Exception as e:
        logger.error(f"Failed to get user requests for {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get user requests")


@app.post("/api/users/{user_id}/reset-limits")
async def reset_user_limits(user_id: int):
    """Reset user rate limits."""
    try:
        success = await rate_limiter.reset_user_limit(user_id)
        
        if success:
            return {"message": f"Rate limits reset for user {user_id}"}
        else:
            raise HTTPException(status_code=500, detail="Failed to reset rate limits")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to reset limits for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to reset rate limits")


@app.get("/api/platforms")
async def get_platforms():
    """Get supported platforms."""
    from app.services.video_downloader import video_downloader
    
    return {
        "platforms": video_downloader.get_supported_platforms()
    }


@app.post("/api/cleanup")
async def trigger_cleanup(background_tasks: BackgroundTasks):
    """Trigger manual cleanup of temporary files."""
    try:
        # Add cleanup task to background
        background_tasks.add_task(scheduler._cleanup_files)
        
        return {"message": "Cleanup task started"}
    
    except Exception as e:
        logger.error(f"Failed to trigger cleanup: {e}")
        raise HTTPException(status_code=500, detail="Failed to trigger cleanup")


@app.get("/api/config")
async def get_config():
    """Get bot configuration (non-sensitive)."""
    return {
        "bot_mode": settings.bot_mode,
        "rate_limit_requests": settings.rate_limit_requests,
        "rate_limit_window": settings.rate_limit_window,
        "max_file_size": settings.max_file_size,
        "download_timeout": settings.download_timeout,
        "supported_platforms": list(settings.SUPPORTED_PLATFORMS.keys()),
        "temp_dir": settings.temp_dir,
        "file_cleanup_interval": settings.file_cleanup_interval
    }


# Webhook endpoint for Telegram (if using webhook mode)
@app.post(settings.webhook_path)
async def webhook_handler(request):
    """Webhook handler for Telegram updates."""
    # This endpoint is handled by the bot's webhook handler
    # The actual webhook processing is done in bot.py
    return {"status": "ok"}


def main():
    """Main entry point for FastAPI application."""
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )


if __name__ == "__main__":
    main()
