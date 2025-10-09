"""
Caching service for SaveVideoBot.
Provides intelligent caching for video metadata and user preferences.
"""

import json
import hashlib
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import redis.asyncio as redis

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class CacheService:
    """Intelligent caching service for video metadata and user data."""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.cache_ttl = {
            'video_info': 3600,  # 1 hour
            'user_preferences': 86400,  # 24 hours
            'platform_stats': 1800,  # 30 minutes
            'download_history': 604800,  # 7 days
            'rate_limit': 60,  # 1 minute
        }
    
    async def init_redis(self) -> None:
        """Initialize Redis connection."""
        try:
            self.redis_client = redis.from_url(settings.redis_url)
            await self.redis_client.ping()
            logger.info("Redis cache connection established")
        except Exception as e:
            logger.error(f"Failed to connect to Redis cache: {e}")
            self.redis_client = None
    
    async def get_video_info(self, url: str) -> Optional[Dict[str, Any]]:
        """Get cached video information."""
        if not self.redis_client:
            return None
        
        try:
            cache_key = f"video_info:{self._hash_url(url)}"
            cached_data = await self.redis_client.get(cache_key)
            
            if cached_data:
                data = json.loads(cached_data)
                logger.debug(f"Cache hit for video info: {url}")
                return data
            
            logger.debug(f"Cache miss for video info: {url}")
            return None
            
        except Exception as e:
            logger.error(f"Error getting video info from cache: {e}")
            return None
    
    async def set_video_info(self, url: str, video_info: Dict[str, Any]) -> None:
        """Cache video information."""
        if not self.redis_client:
            return
        
        try:
            cache_key = f"video_info:{self._hash_url(url)}"
            data = json.dumps(video_info, default=str)
            
            await self.redis_client.setex(
                cache_key, 
                self.cache_ttl['video_info'], 
                data
            )
            
            logger.debug(f"Cached video info: {url}")
            
        except Exception as e:
            logger.error(f"Error caching video info: {e}")
    
    async def get_user_preferences(self, user_id: int) -> Dict[str, Any]:
        """Get cached user preferences."""
        if not self.redis_client:
            return {}
        
        try:
            cache_key = f"user_prefs:{user_id}"
            cached_data = await self.redis_client.get(cache_key)
            
            if cached_data:
                data = json.loads(cached_data)
                logger.debug(f"Cache hit for user preferences: {user_id}")
                return data
            
            logger.debug(f"Cache miss for user preferences: {user_id}")
            return {}
            
        except Exception as e:
            logger.error(f"Error getting user preferences from cache: {e}")
            return {}
    
    async def set_user_preferences(self, user_id: int, preferences: Dict[str, Any]) -> None:
        """Cache user preferences."""
        if not self.redis_client:
            return
        
        try:
            cache_key = f"user_prefs:{user_id}"
            data = json.dumps(preferences, default=str)
            
            await self.redis_client.setex(
                cache_key, 
                self.cache_ttl['user_preferences'], 
                data
            )
            
            logger.debug(f"Cached user preferences: {user_id}")
            
        except Exception as e:
            logger.error(f"Error caching user preferences: {e}")
    
    async def get_platform_stats(self, platform: str) -> Optional[Dict[str, Any]]:
        """Get cached platform statistics."""
        if not self.redis_client:
            return None
        
        try:
            cache_key = f"platform_stats:{platform}"
            cached_data = await self.redis_client.get(cache_key)
            
            if cached_data:
                data = json.loads(cached_data)
                logger.debug(f"Cache hit for platform stats: {platform}")
                return data
            
            logger.debug(f"Cache miss for platform stats: {platform}")
            return None
            
        except Exception as e:
            logger.error(f"Error getting platform stats from cache: {e}")
            return None
    
    async def set_platform_stats(self, platform: str, stats: Dict[str, Any]) -> None:
        """Cache platform statistics."""
        if not self.redis_client:
            return
        
        try:
            cache_key = f"platform_stats:{platform}"
            data = json.dumps(stats, default=str)
            
            await self.redis_client.setex(
                cache_key, 
                self.cache_ttl['platform_stats'], 
                data
            )
            
            logger.debug(f"Cached platform stats: {platform}")
            
        except Exception as e:
            logger.error(f"Error caching platform stats: {e}")
    
    async def add_download_history(self, user_id: int, download_info: Dict[str, Any]) -> None:
        """Add download to user's history."""
        if not self.redis_client:
            return
        
        try:
            cache_key = f"download_history:{user_id}"
            
            # Get existing history
            existing_data = await self.redis_client.get(cache_key)
            history = json.loads(existing_data) if existing_data else []
            
            # Add new download
            history.append({
                **download_info,
                'timestamp': datetime.utcnow().isoformat()
            })
            
            # Keep only last 50 downloads
            history = history[-50:]
            
            # Save back to cache
            data = json.dumps(history, default=str)
            await self.redis_client.setex(
                cache_key, 
                self.cache_ttl['download_history'], 
                data
            )
            
            logger.debug(f"Added to download history: {user_id}")
            
        except Exception as e:
            logger.error(f"Error adding to download history: {e}")
    
    async def get_download_history(self, user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """Get user's download history."""
        if not self.redis_client:
            return []
        
        try:
            cache_key = f"download_history:{user_id}"
            cached_data = await self.redis_client.get(cache_key)
            
            if cached_data:
                history = json.loads(cached_data)
                logger.debug(f"Cache hit for download history: {user_id}")
                return history[-limit:]
            
            logger.debug(f"Cache miss for download history: {user_id}")
            return []
            
        except Exception as e:
            logger.error(f"Error getting download history from cache: {e}")
            return []
    
    async def increment_platform_usage(self, platform: str) -> None:
        """Increment platform usage counter."""
        if not self.redis_client:
            return
        
        try:
            cache_key = f"platform_usage:{platform}"
            await self.redis_client.incr(cache_key)
            await self.redis_client.expire(cache_key, 86400)  # 24 hours
            
            logger.debug(f"Incremented platform usage: {platform}")
            
        except Exception as e:
            logger.error(f"Error incrementing platform usage: {e}")
    
    async def get_top_platforms(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top platforms by usage."""
        if not self.redis_client:
            return []
        
        try:
            # Get all platform usage keys
            keys = await self.redis_client.keys("platform_usage:*")
            
            platforms = []
            for key in keys:
                platform = key.decode().split(":", 1)[1]
                usage = await self.redis_client.get(key)
                if usage:
                    platforms.append({
                        'platform': platform,
                        'usage': int(usage)
                    })
            
            # Sort by usage and return top N
            platforms.sort(key=lambda x: x['usage'], reverse=True)
            return platforms[:limit]
            
        except Exception as e:
            logger.error(f"Error getting top platforms: {e}")
            return []
    
    async def clear_user_cache(self, user_id: int) -> None:
        """Clear all cache for a specific user."""
        if not self.redis_client:
            return
        
        try:
            # Clear user preferences
            await self.redis_client.delete(f"user_prefs:{user_id}")
            
            # Clear download history
            await self.redis_client.delete(f"download_history:{user_id}")
            
            logger.info(f"Cleared cache for user: {user_id}")
            
        except Exception as e:
            logger.error(f"Error clearing user cache: {e}")
    
    async def clear_all_cache(self) -> None:
        """Clear all cache data."""
        if not self.redis_client:
            return
        
        try:
            await self.redis_client.flushdb()
            logger.info("Cleared all cache data")
            
        except Exception as e:
            logger.error(f"Error clearing all cache: {e}")
    
    async def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        if not self.redis_client:
            return {}
        
        try:
            info = await self.redis_client.info()
            
            return {
                'connected_clients': info.get('connected_clients', 0),
                'used_memory': info.get('used_memory_human', '0B'),
                'total_commands_processed': info.get('total_commands_processed', 0),
                'keyspace_hits': info.get('keyspace_hits', 0),
                'keyspace_misses': info.get('keyspace_misses', 0),
                'hit_rate': self._calculate_hit_rate(info),
            }
            
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {}
    
    def _hash_url(self, url: str) -> str:
        """Create hash for URL."""
        return hashlib.md5(url.encode()).hexdigest()
    
    def _calculate_hit_rate(self, info: Dict[str, Any]) -> float:
        """Calculate cache hit rate."""
        hits = info.get('keyspace_hits', 0)
        misses = info.get('keyspace_misses', 0)
        total = hits + misses
        
        if total == 0:
            return 0.0
        
        return (hits / total) * 100


# Global cache service instance
cache_service = CacheService()
