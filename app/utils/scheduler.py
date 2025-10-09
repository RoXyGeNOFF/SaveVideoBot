"""
File cleanup scheduler for temporary files.
"""

import asyncio
import os
import time
from pathlib import Path
from typing import List

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class FileCleanupScheduler:
    """Scheduler for cleaning up temporary files."""
    
    def __init__(self):
        self.temp_dir = Path(settings.temp_dir)
        self.cleanup_interval = settings.file_cleanup_interval
        self.running = False
    
    async def start(self) -> None:
        """Start the cleanup scheduler."""
        if self.running:
            return
        
        self.running = True
        logger.info("Starting file cleanup scheduler")
        
        # Create temp directory if it doesn't exist
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Start cleanup task
        asyncio.create_task(self._cleanup_loop())
    
    async def stop(self) -> None:
        """Stop the cleanup scheduler."""
        self.running = False
        logger.info("Stopping file cleanup scheduler")
    
    async def _cleanup_loop(self) -> None:
        """Main cleanup loop."""
        while self.running:
            try:
                await self._cleanup_files()
                await asyncio.sleep(self.cleanup_interval)
            except Exception as e:
                logger.error("Error in cleanup loop", exc_info=e)
                await asyncio.sleep(60)  # Wait 1 minute before retry
    
    async def _cleanup_files(self) -> None:
        """Clean up old temporary files."""
        if not self.temp_dir.exists():
            return
        
        current_time = time.time()
        cleaned_count = 0
        total_size = 0
        
        for file_path in self.temp_dir.rglob("*"):
            if not file_path.is_file():
                continue
            
            try:
                # Check if file is older than cleanup interval
                file_age = current_time - file_path.stat().st_mtime
                if file_age > self.cleanup_interval:
                    file_size = file_path.stat().st_size
                    file_path.unlink()
                    cleaned_count += 1
                    total_size += file_size
                    logger.debug(f"Cleaned up file: {file_path}")
            
            except Exception as e:
                logger.warning(f"Failed to clean up file {file_path}: {e}")
        
        if cleaned_count > 0:
            logger.info(f"Cleaned up {cleaned_count} files, freed {total_size} bytes")
    
    async def cleanup_user_files(self, user_id: int) -> None:
        """Clean up files for specific user."""
        user_dir = self.temp_dir / str(user_id)
        if not user_dir.exists():
            return
        
        cleaned_count = 0
        total_size = 0
        
        for file_path in user_dir.rglob("*"):
            if not file_path.is_file():
                continue
            
            try:
                file_size = file_path.stat().st_size
                file_path.unlink()
                cleaned_count += 1
                total_size += file_size
            except Exception as e:
                logger.warning(f"Failed to clean up user file {file_path}: {e}")
        
        # Remove empty directories
        try:
            user_dir.rmdir()
        except OSError:
            pass  # Directory not empty or doesn't exist
        
        if cleaned_count > 0:
            logger.info(f"Cleaned up {cleaned_count} files for user {user_id}, freed {total_size} bytes")


# Global scheduler instance
scheduler = FileCleanupScheduler()
