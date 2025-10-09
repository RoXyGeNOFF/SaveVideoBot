"""
Configuration module for SaveVideoBot.
Uses Pydantic for validation and type safety.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field, validator


class Settings(BaseSettings):
    """Application settings with validation."""
    
    # Telegram Bot Configuration
    bot_token: str = Field(..., env="BOT_TOKEN")
    admin_ids: list[int] = Field(..., env="ADMIN_ID")
    
    # Database Configuration
    postgres_url: str = Field(..., env="POSTGRES_URL")
    postgres_host: str = Field("localhost", env="POSTGRES_HOST")
    postgres_port: int = Field(5432, env="POSTGRES_PORT")
    postgres_user: str = Field("user", env="POSTGRES_USER")
    postgres_password: str = Field("password", env="POSTGRES_PASSWORD")
    postgres_db: str = Field("botdb", env="POSTGRES_DB")
    
    # Redis Configuration
    redis_url: str = Field(..., env="REDIS_URL")
    redis_host: str = Field("localhost", env="REDIS_HOST")
    redis_port: int = Field(6379, env="REDIS_PORT")
    redis_db: int = Field(0, env="REDIS_DB")
    
    # Bot Mode Configuration
    bot_mode: str = Field("webhook", env="BOT_MODE")
    webhook_url: Optional[str] = Field(None, env="WEBHOOK_URL")
    webhook_path: str = Field("/webhook", env="WEBHOOK_PATH")
    webhook_secret: Optional[str] = Field(None, env="WEBHOOK_SECRET")
    
    # Server Configuration
    host: str = Field("0.0.0.0", env="HOST")
    port: int = Field(8000, env="PORT")
    debug: bool = Field(False, env="DEBUG")
    
    # yt-dlp Configuration
    yt_dlp_opts: str = Field("--no-warnings -f best", env="YT_DLP_OPTS")
    max_file_size: int = Field(500_000_000, env="MAX_FILE_SIZE")  # 500MB
    download_timeout: int = Field(300, env="DOWNLOAD_TIMEOUT")  # 5 minutes
    
    # Rate Limiting
    rate_limit_requests: int = Field(10, env="RATE_LIMIT_REQUESTS")
    rate_limit_window: int = Field(60, env="RATE_LIMIT_WINDOW")
    
    # File Management
    temp_dir: str = Field("/tmp/savevideobot", env="TEMP_DIR")
    file_cleanup_interval: int = Field(900, env="FILE_CLEANUP_INTERVAL")  # 15 minutes
    
    # Monitoring
    enable_metrics: bool = Field(True, env="ENABLE_METRICS")
    metrics_port: int = Field(9090, env="METRICS_PORT")
    
    # Logging
    log_level: str = Field("INFO", env="LOG_LEVEL")
    log_format: str = Field("json", env="LOG_FORMAT")
    
    @validator("bot_mode")
    def validate_bot_mode(cls, v):
        """Validate bot mode is either webhook or polling."""
        if v not in ["webhook", "polling"]:
            raise ValueError("BOT_MODE must be either 'webhook' or 'polling'")
        return v
    
    @validator("admin_ids", pre=True)
    def parse_admin_ids(cls, v):
        """Parse admin IDs from comma-separated string or list."""
        if isinstance(v, str):
            return [int(x.strip()) for x in v.split(',') if x.strip()]
        elif isinstance(v, list):
            return [int(x) for x in v]
        else:
            return [int(v)]
    
    @validator("log_level")
    def validate_log_level(cls, v):
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"LOG_LEVEL must be one of {valid_levels}")
        return v.upper()
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()

# Supported platforms for video downloading
SUPPORTED_PLATFORMS = {
    "youtube.com": "YouTube",
    "youtu.be": "YouTube",
    "tiktok.com": "TikTok",
    "instagram.com": "Instagram",
    "twitter.com": "Twitter",
    "x.com": "Twitter",
    "facebook.com": "Facebook",
    "fb.watch": "Facebook",
    "reddit.com": "Reddit",
    "vimeo.com": "Vimeo",
    "dailymotion.com": "Dailymotion",
    "twitch.tv": "Twitch",
    "bilibili.com": "Bilibili",
    "vk.com": "VKontakte",
}

# Supported languages
SUPPORTED_LANGUAGES = {
    "ru": "Русский",
    "en": "English",
}

# Default language
DEFAULT_LANGUAGE = "ru"
