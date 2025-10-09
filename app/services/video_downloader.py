"""
Video downloader service for SaveVideoBot.
Handles downloading videos from various platforms using yt-dlp.
"""

import os
import re
import hashlib
import asyncio
import tempfile
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from urllib.parse import urlparse
import yt_dlp
from yt_dlp import DownloadError

from app.config import settings, SUPPORTED_PLATFORMS
from app.utils.logger import get_logger

logger = get_logger(__name__)


class VideoDownloader:
    """Service for downloading videos from various platforms."""
    
    def __init__(self):
        self.temp_dir = Path(settings.temp_dir)
        self.max_file_size = settings.max_file_size
        self.download_timeout = settings.download_timeout
        self.yt_dlp_opts = settings.yt_dlp_opts.split()
        
        # Create temp directory
        self.temp_dir.mkdir(parents=True, exist_ok=True)
    
    def detect_platform(self, url: str) -> Optional[str]:
        """Detect platform from URL."""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            
            # Remove www. prefix
            if domain.startswith('www.'):
                domain = domain[4:]
            
            # Check for exact matches
            for platform_domain, platform_name in SUPPORTED_PLATFORMS.items():
                if domain == platform_domain or domain.endswith(f'.{platform_domain}'):
                    return platform_name
            
            # Check for partial matches
            for platform_domain, platform_name in SUPPORTED_PLATFORMS.items():
                if platform_domain in domain:
                    return platform_name
            
            return None
        
        except Exception as e:
            logger.error(f"Failed to detect platform for URL {url}: {e}")
            return None
    
    def is_supported_url(self, url: str) -> bool:
        """Check if URL is supported."""
        return self.detect_platform(url) is not None
    
    def get_url_hash(self, url: str) -> str:
        """Get hash of URL for caching."""
        return hashlib.md5(url.encode()).hexdigest()
    
    async def get_video_info(self, url: str) -> Optional[Dict[str, Any]]:
        """Get video information without downloading."""
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                if not info:
                    return None
                
                # Extract relevant information
                video_info = {
                    'id': info.get('id', ''),
                    'title': info.get('title', 'Unknown Title'),
                    'duration': info.get('duration', 0),
                    'uploader': info.get('uploader', 'Unknown'),
                    'uploader_id': info.get('uploader_id', ''),
                    'view_count': info.get('view_count', 0),
                    'like_count': info.get('like_count', 0),
                    'description': info.get('description', ''),
                    'thumbnail': info.get('thumbnail', ''),
                    'webpage_url': info.get('webpage_url', url),
                    'platform': self.detect_platform(url),
                    'formats': []
                }
                
                # Get available formats
                formats = info.get('formats', [])
                for fmt in formats:
                    if fmt.get('vcodec') != 'none' or fmt.get('acodec') != 'none':
                        video_info['formats'].append({
                            'format_id': fmt.get('format_id', ''),
                            'ext': fmt.get('ext', ''),
                            'resolution': fmt.get('resolution', ''),
                            'filesize': fmt.get('filesize', 0),
                            'vcodec': fmt.get('vcodec', ''),
                            'acodec': fmt.get('acodec', ''),
                        })
                
                return video_info
        
        except DownloadError as e:
            logger.error(f"Download error getting video info for {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error getting video info for {url}: {e}")
            return None
    
    async def download_video(
        self,
        url: str,
        user_id: int,
        format_type: str = "video",
        quality: str = "best"
    ) -> Optional[Dict[str, Any]]:
        """
        Download video or audio from URL.
        
        Args:
            url: Video URL
            user_id: User ID for temp directory
            format_type: "video" or "audio"
            quality: Quality preference ("best", "worst", specific format)
        
        Returns:
            Dict with download info or None if failed
        """
        try:
            # Create user-specific temp directory
            user_temp_dir = self.temp_dir / str(user_id)
            user_temp_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate filename
            url_hash = self.get_url_hash(url)
            if format_type == "audio":
                filename_template = f"{url_hash}.%(ext)s"
                format_selector = "bestaudio/best"
            else:
                filename_template = f"{url_hash}.%(ext)s"
                format_selector = f"{quality}[height<=1080]"
            
            # Configure yt-dlp options
            ydl_opts = {
                'outtmpl': str(user_temp_dir / filename_template),
                'format': format_selector,
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
                'max_filesize': self.max_file_size,
                'max_downloads': 1,
            }
            
            # Add custom options from config
            if self.yt_dlp_opts:
                for opt in self.yt_dlp_opts:
                    if opt.startswith('--'):
                        key = opt[2:].replace('-', '_')
                        ydl_opts[key] = True
                    elif '=' in opt:
                        key, value = opt.split('=', 1)
                        key = key[2:].replace('-', '_')
                        ydl_opts[key] = value
            
            # Download with timeout
            result = await asyncio.wait_for(
                self._download_with_ydl(url, ydl_opts),
                timeout=self.download_timeout
            )
            
            if result:
                # Find downloaded file
                downloaded_file = self._find_downloaded_file(user_temp_dir, url_hash)
                if downloaded_file:
                    file_size = downloaded_file.stat().st_size
                    
                    return {
                        'file_path': str(downloaded_file),
                        'file_size': file_size,
                        'filename': downloaded_file.name,
                        'format_type': format_type,
                        'platform': self.detect_platform(url),
                        'url': url,
                    }
            
            return None
        
        except asyncio.TimeoutError:
            logger.error(f"Download timeout for {url}")
            return None
        except DownloadError as e:
            logger.error(f"Download error for {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error downloading {url}: {e}")
            return None
    
    async def _download_with_ydl(self, url: str, ydl_opts: Dict[str, Any]) -> bool:
        """Download video using yt-dlp in thread pool."""
        def download():
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                    return True
            except Exception as e:
                logger.error(f"yt-dlp download error: {e}")
                return False
        
        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, download)
    
    def _find_downloaded_file(self, directory: Path, url_hash: str) -> Optional[Path]:
        """Find downloaded file by hash."""
        try:
            for file_path in directory.glob(f"{url_hash}.*"):
                if file_path.is_file():
                    return file_path
            return None
        except Exception as e:
            logger.error(f"Error finding downloaded file: {e}")
            return None
    
    async def cleanup_user_files(self, user_id: int) -> None:
        """Clean up user's temporary files."""
        try:
            user_temp_dir = self.temp_dir / str(user_id)
            if user_temp_dir.exists():
                for file_path in user_temp_dir.glob("*"):
                    if file_path.is_file():
                        file_path.unlink()
                        logger.debug(f"Cleaned up file: {file_path}")
                
                # Remove empty directory
                try:
                    user_temp_dir.rmdir()
                except OSError:
                    pass  # Directory not empty
        except Exception as e:
            logger.error(f"Error cleaning up files for user {user_id}: {e}")
    
    def get_supported_platforms(self) -> Dict[str, str]:
        """Get list of supported platforms."""
        return SUPPORTED_PLATFORMS.copy()
    
    def validate_url(self, url: str) -> Tuple[bool, str]:
        """Validate URL format."""
        try:
            parsed = urlparse(url)
            if not parsed.scheme or not parsed.netloc:
                return False, "Invalid URL format"
            
            if parsed.scheme not in ['http', 'https']:
                return False, "URL must use HTTP or HTTPS protocol"
            
            return True, "Valid URL"
        
        except Exception as e:
            return False, f"URL validation error: {e}"


# Global video downloader instance
video_downloader = VideoDownloader()
