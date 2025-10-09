"""
Metrics service for SaveVideoBot.
Provides Prometheus metrics for monitoring.
"""

import time
from typing import Dict, Any
from prometheus_client import Counter, Histogram, Gauge, Info, generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Prometheus metrics
download_requests_total = Counter(
    'savevideobot_download_requests_total',
    'Total number of download requests',
    ['platform', 'status']
)

download_duration_seconds = Histogram(
    'savevideobot_download_duration_seconds',
    'Time spent downloading videos',
    ['platform'],
    buckets=[1, 5, 10, 30, 60, 120, 300, 600, 1800]
)

file_size_bytes = Histogram(
    'savevideobot_file_size_bytes',
    'Size of downloaded files',
    ['platform'],
    buckets=[1024*1024, 10*1024*1024, 50*1024*1024, 100*1024*1024, 500*1024*1024, 1024*1024*1024]
)

active_downloads = Gauge(
    'savevideobot_active_downloads',
    'Number of currently active downloads'
)

rate_limit_hits = Counter(
    'savevideobot_rate_limit_hits_total',
    'Total number of rate limit hits',
    ['user_id']
)

bot_info = Info(
    'savevideobot_info',
    'Information about the bot'
)

# Set bot info
bot_info.info({
    'version': '1.0.0',
    'description': 'SaveVideoBot - Telegram bot for downloading videos'
})


class MetricsService:
    """Service for collecting and exposing metrics."""
    
    def __init__(self):
        self.active_downloads_count = 0
    
    def record_download_request(self, platform: str, status: str) -> None:
        """Record a download request."""
        download_requests_total.labels(platform=platform, status=status).inc()
        logger.debug(f"Recorded download request: {platform} - {status}")
    
    def record_download_duration(self, platform: str, duration: float) -> None:
        """Record download duration."""
        download_duration_seconds.labels(platform=platform).observe(duration)
        logger.debug(f"Recorded download duration: {platform} - {duration}s")
    
    def record_file_size(self, platform: str, size: int) -> None:
        """Record file size."""
        file_size_bytes.labels(platform=platform).observe(size)
        logger.debug(f"Recorded file size: {platform} - {size} bytes")
    
    def increment_active_downloads(self) -> None:
        """Increment active downloads counter."""
        self.active_downloads_count += 1
        active_downloads.set(self.active_downloads_count)
        logger.debug(f"Active downloads: {self.active_downloads_count}")
    
    def decrement_active_downloads(self) -> None:
        """Decrement active downloads counter."""
        self.active_downloads_count = max(0, self.active_downloads_count - 1)
        active_downloads.set(self.active_downloads_count)
        logger.debug(f"Active downloads: {self.active_downloads_count}")
    
    def record_rate_limit_hit(self, user_id: int) -> None:
        """Record a rate limit hit."""
        rate_limit_hits.labels(user_id=str(user_id)).inc()
        logger.debug(f"Recorded rate limit hit for user {user_id}")
    
    def get_metrics(self) -> str:
        """Get Prometheus metrics in text format."""
        return generate_latest()
    
    def get_metrics_response(self) -> Response:
        """Get FastAPI response with metrics."""
        return Response(
            content=generate_latest(),
            media_type=CONTENT_TYPE_LATEST
        )
    
    def get_custom_metrics(self) -> Dict[str, Any]:
        """Get custom metrics for admin panel."""
        return {
            "active_downloads": self.active_downloads_count,
            "total_requests": sum([
                download_requests_total.labels(platform=platform, status=status)._value.get()
                for platform in ["youtube", "tiktok", "instagram", "twitter", "facebook", "reddit", "other"]
                for status in ["pending", "processing", "completed", "failed"]
            ]),
            "success_rate": self._calculate_success_rate(),
            "avg_download_time": self._calculate_avg_download_time(),
        }
    
    def _calculate_success_rate(self) -> float:
        """Calculate success rate from metrics."""
        try:
            total_requests = sum([
                download_requests_total.labels(platform=platform, status=status)._value.get()
                for platform in ["youtube", "tiktok", "instagram", "twitter", "facebook", "reddit", "other"]
                for status in ["pending", "processing", "completed", "failed"]
            ])
            
            successful_requests = sum([
                download_requests_total.labels(platform=platform, status="completed")._value.get()
                for platform in ["youtube", "tiktok", "instagram", "twitter", "facebook", "reddit", "other"]
            ])
            
            if total_requests == 0:
                return 0.0
            
            return (successful_requests / total_requests) * 100
        except Exception as e:
            logger.error(f"Failed to calculate success rate: {e}")
            return 0.0
    
    def _calculate_avg_download_time(self) -> float:
        """Calculate average download time from metrics."""
        try:
            # This is a simplified calculation
            # In a real implementation, you might want to store more detailed metrics
            return 0.0
        except Exception as e:
            logger.error(f"Failed to calculate average download time: {e}")
            return 0.0


# Global metrics service instance
metrics_service = MetricsService()
