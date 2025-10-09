"""
Celery application for SaveVideoBot.
Handles background video downloading tasks.
"""

import os
import asyncio
from typing import Optional, Dict, Any
from celery import Celery
from celery.signals import worker_ready, worker_shutdown

from app.config import settings
from app.services.video_downloader import video_downloader
from app.services.db import db_service
from app.services.metrics import metrics_service
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Create Celery app
celery_app = Celery(
    'savevideobot',
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=['app.celery_app']
)

# Celery configuration
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=settings.download_timeout + 60,  # Add 1 minute buffer
    task_soft_time_limit=settings.download_timeout,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    worker_disable_rate_limits=True,
    result_expires=3600,  # 1 hour
    task_routes={
        'app.celery_app.download_video_task': {'queue': 'downloads'},
        'app.celery_app.cleanup_files_task': {'queue': 'cleanup'},
    },
    task_default_queue='downloads',
    task_queues={
        'downloads': {
            'exchange': 'downloads',
            'routing_key': 'downloads',
        },
        'cleanup': {
            'exchange': 'cleanup',
            'routing_key': 'cleanup',
        },
    },
)


@celery_app.task(bind=True, name='app.celery_app.download_video_task')
def download_video_task(self, request_id: str, url: str, user_id: int, format_type: str = "video", quality: str = "best"):
    """
    Background task for downloading videos.
    
    Args:
        request_id: Database request ID
        url: Video URL
        user_id: User ID
        format_type: "video" or "audio"
        quality: Quality preference
    
    Returns:
        Dict with download result
    """
    logger.info(f"Starting download task {self.request.id} for request {request_id}")
    
    try:
        # Update request status to processing
        asyncio.run(db_service.update_download_request(
            request_id,
            status="processing"
        ))
        
        # Increment active downloads counter
        metrics_service.increment_active_downloads()
        
        # Get video info first
        video_info = asyncio.run(video_downloader.get_video_info(url))
        if not video_info:
            raise Exception("Failed to get video information")
        
        # Download video
        download_result = asyncio.run(video_downloader.download_video(
            url=url,
            user_id=user_id,
            format_type=format_type,
            quality=quality
        ))
        
        if not download_result:
            raise Exception("Download failed")
        
        # Update request with success
        asyncio.run(db_service.update_download_request(
            request_id,
            status="completed",
            title=video_info.get('title'),
            duration=video_info.get('duration'),
            file_size=download_result.get('file_size')
        ))
        
        # Update statistics
        platform = video_downloader.detect_platform(url) or "unknown"
        asyncio.run(db_service.update_user_stats(
            user_id=user_id,
            successful=True,
            file_size=download_result.get('file_size', 0)
        ))
        asyncio.run(db_service.update_platform_stats(platform, successful=True))
        
        # Record metrics
        metrics_service.record_download_request(platform, "completed")
        metrics_service.record_file_size(platform, download_result.get('file_size', 0))
        
        # Decrement active downloads counter
        metrics_service.decrement_active_downloads()
        
        logger.info(f"Download task {self.request.id} completed successfully")
        
        return {
            'success': True,
            'request_id': request_id,
            'download_result': download_result,
            'video_info': video_info
        }
    
    except Exception as e:
        logger.error(f"Download task {self.request.id} failed: {e}")
        
        # Update request with failure
        asyncio.run(db_service.update_download_request(
            request_id,
            status="failed",
            error_message=str(e)
        ))
        
        # Update statistics
        platform = video_downloader.detect_platform(url) or "unknown"
        asyncio.run(db_service.update_user_stats(
            user_id=user_id,
            successful=False
        ))
        asyncio.run(db_service.update_platform_stats(platform, successful=False))
        
        # Record metrics
        metrics_service.record_download_request(platform, "failed")
        
        # Decrement active downloads counter
        metrics_service.decrement_active_downloads()
        
        # Re-raise exception for Celery to handle
        raise self.retry(exc=e, countdown=60, max_retries=3)


@celery_app.task(name='app.celery_app.cleanup_files_task')
def cleanup_files_task(user_id: int):
    """
    Background task for cleaning up user files.
    
    Args:
        user_id: User ID to clean up files for
    """
    logger.info(f"Starting cleanup task for user {user_id}")
    
    try:
        asyncio.run(video_downloader.cleanup_user_files(user_id))
        logger.info(f"Cleanup task completed for user {user_id}")
        return {'success': True, 'user_id': user_id}
    
    except Exception as e:
        logger.error(f"Cleanup task failed for user {user_id}: {e}")
        return {'success': False, 'user_id': user_id, 'error': str(e)}


@celery_app.task(name='app.celery_app.periodic_cleanup_task')
def periodic_cleanup_task():
    """
    Periodic task for cleaning up old files.
    Should be called by Celery Beat scheduler.
    """
    logger.info("Starting periodic cleanup task")
    
    try:
        from app.utils.scheduler import scheduler
        asyncio.run(scheduler._cleanup_files())
        logger.info("Periodic cleanup task completed")
        return {'success': True}
    
    except Exception as e:
        logger.error(f"Periodic cleanup task failed: {e}")
        return {'success': False, 'error': str(e)}


@worker_ready.connect
def worker_ready_handler(sender=None, **kwargs):
    """Handler for when worker is ready."""
    logger.info("Celery worker is ready")


@worker_shutdown.connect
def worker_shutdown_handler(sender=None, **kwargs):
    """Handler for when worker is shutting down."""
    logger.info("Celery worker is shutting down")


# Celery Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    'periodic-cleanup': {
        'task': 'app.celery_app.periodic_cleanup_task',
        'schedule': settings.file_cleanup_interval,  # Run every cleanup interval
    },
}

celery_app.conf.timezone = 'UTC'
