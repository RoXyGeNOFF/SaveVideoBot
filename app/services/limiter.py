"""
Rate limiting service for SaveVideoBot.
Implements Redis-based rate limiting with sliding window.
"""

import time
from typing import Optional, Tuple, Dict
import redis.asyncio as redis
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class RateLimiter:
    """Redis-based rate limiter with sliding window."""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.requests_limit = settings.rate_limit_requests
        self.window_seconds = settings.rate_limit_window
    
    async def init_redis(self) -> None:
        """Initialize Redis connection."""
        try:
            self.redis_client = redis.from_url(settings.redis_url, decode_responses=True)
            # Test connection
            await self.redis_client.ping()
            logger.info("Redis connection established for rate limiter")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    async def is_allowed(self, user_id: int) -> Tuple[bool, Dict]:
        """
        Check if user is allowed to make a request.
        Returns (is_allowed, rate_limit_info)
        """
        if not self.redis_client:
            await self.init_redis()
        
        current_time = time.time()
        window_start = current_time - self.window_seconds
        
        # Redis key for user's request history
        key = f"rate_limit:{user_id}"
        
        try:
            # Remove old requests outside the window
            await self.redis_client.zremrangebyscore(key, 0, window_start)
            
            # Count current requests in window
            current_requests = await self.redis_client.zcard(key)
            
            if current_requests >= self.requests_limit:
                # Get oldest request time to calculate reset time
                oldest_requests = await self.redis_client.zrange(key, 0, 0, withscores=True)
                if oldest_requests:
                    oldest_time = oldest_requests[0][1]
                    reset_time = int(oldest_time + self.window_seconds)
                else:
                    reset_time = int(current_time + self.window_seconds)
                
                return False, {
                    "allowed": False,
                    "limit": self.requests_limit,
                    "remaining": 0,
                    "reset_time": reset_time,
                    "retry_after": max(0, reset_time - int(current_time))
                }
            
            # Add current request
            await self.redis_client.zadd(key, {str(current_time): current_time})
            await self.redis_client.expire(key, self.window_seconds)
            
            remaining = self.requests_limit - current_requests - 1
            return True, {
                "allowed": True,
                "limit": self.requests_limit,
                "remaining": remaining,
                "reset_time": int(current_time + self.window_seconds),
                "retry_after": 0
            }
        
        except Exception as e:
            logger.error(f"Rate limiter error for user {user_id}: {e}")
            # Allow request if Redis is down
            return True, {
                "allowed": True,
                "limit": self.requests_limit,
                "remaining": self.requests_limit - 1,
                "reset_time": int(current_time + self.window_seconds),
                "retry_after": 0
            }
    
    async def get_user_stats(self, user_id: int) -> Dict:
        """Get user's current rate limit stats."""
        if not self.redis_client:
            await self.init_redis()
        
        current_time = time.time()
        window_start = current_time - self.window_seconds
        key = f"rate_limit:{user_id}"
        
        try:
            # Remove old requests
            await self.redis_client.zremrangebyscore(key, 0, window_start)
            
            # Get current requests
            current_requests = await self.redis_client.zcard(key)
            remaining = max(0, self.requests_limit - current_requests)
            
            # Get oldest request for reset time
            oldest_requests = await self.redis_client.zrange(key, 0, 0, withscores=True)
            if oldest_requests:
                oldest_time = oldest_requests[0][1]
                reset_time = int(oldest_time + self.window_seconds)
            else:
                reset_time = int(current_time + self.window_seconds)
            
            return {
                "limit": self.requests_limit,
                "used": current_requests,
                "remaining": remaining,
                "reset_time": reset_time,
                "window_seconds": self.window_seconds
            }
        
        except Exception as e:
            logger.error(f"Failed to get rate limit stats for user {user_id}: {e}")
            return {
                "limit": self.requests_limit,
                "used": 0,
                "remaining": self.requests_limit,
                "reset_time": int(current_time + self.window_seconds),
                "window_seconds": self.window_seconds
            }
    
    async def reset_user_limit(self, user_id: int) -> bool:
        """Reset rate limit for specific user."""
        if not self.redis_client:
            await self.init_redis()
        
        key = f"rate_limit:{user_id}"
        try:
            await self.redis_client.delete(key)
            logger.info(f"Reset rate limit for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to reset rate limit for user {user_id}: {e}")
            return False


class RateLimitMiddleware(BaseMiddleware):
    """Aiogram middleware for rate limiting."""
    
    def __init__(self, rate_limiter: RateLimiter):
        self.rate_limiter = rate_limiter
    
    async def __call__(
        self,
        handler,
        event: TelegramObject,
        data: dict
    ):
        # Only apply rate limiting to messages from users
        if not isinstance(event, TelegramObject) or not hasattr(event, 'from_user'):
            return await handler(event, data)
        
        user: User = event.from_user
        if not user:
            return await handler(event, data)
        
        # Check rate limit
        is_allowed, rate_info = await self.rate_limiter.is_allowed(user.id)
        
        if not is_allowed:
            logger.warning(f"Rate limit exceeded for user {user.id}")
            # You can customize this behavior based on your needs
            # For now, we'll just log and continue
            # In a real implementation, you might want to send a message to the user
        
        # Add rate limit info to data for handlers to use
        data['rate_limit_info'] = rate_info
        
        return await handler(event, data)


# Global rate limiter instance
rate_limiter = RateLimiter()
