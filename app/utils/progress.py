"""
Progress tracking utilities for SaveVideoBot.
Provides real-time progress updates for downloads.
"""

import asyncio
from typing import Dict, Any, Optional
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

from app.utils.logger import get_logger

logger = get_logger(__name__)


class ProgressTracker:
    """Track and display download progress."""
    
    def __init__(self):
        self.active_downloads: Dict[str, Dict[str, Any]] = {}
    
    async def start_progress(
        self, 
        message: Message, 
        request_id: str, 
        video_info: Dict[str, Any]
    ) -> None:
        """Start progress tracking for a download."""
        try:
            self.active_downloads[request_id] = {
                'message': message,
                'video_info': video_info,
                'progress': 0,
                'status': 'starting',
                'start_time': asyncio.get_event_loop().time()
            }
            
            # Send initial progress message
            await self._update_progress(request_id, 0, "Инициализация загрузки...")
            
        except Exception as e:
            logger.error(f"Error starting progress tracking: {e}")
    
    async def update_progress(
        self, 
        request_id: str, 
        progress: int, 
        status: str = "Загрузка..."
    ) -> None:
        """Update download progress."""
        try:
            if request_id in self.active_downloads:
                self.active_downloads[request_id]['progress'] = progress
                self.active_downloads[request_id]['status'] = status
                await self._update_progress(request_id, progress, status)
        except Exception as e:
            logger.error(f"Error updating progress: {e}")
    
    async def complete_progress(
        self, 
        request_id: str, 
        success: bool = True, 
        error_message: str = None
    ) -> None:
        """Complete progress tracking."""
        try:
            if request_id in self.active_downloads:
                if success:
                    await self._update_progress(request_id, 100, "✅ Загрузка завершена!")
                else:
                    await self._update_progress(
                        request_id, 
                        0, 
                        f"❌ Ошибка: {error_message or 'Неизвестная ошибка'}"
                    )
                
                # Clean up
                del self.active_downloads[request_id]
        except Exception as e:
            logger.error(f"Error completing progress: {e}")
    
    async def _update_progress(self, request_id: str, progress: int, status: str) -> None:
        """Update progress message."""
        try:
            if request_id not in self.active_downloads:
                return
            
            download_info = self.active_downloads[request_id]
            message = download_info['message']
            video_info = download_info['video_info']
            
            # Create progress bar
            progress_bar = self._create_progress_bar(progress)
            
            # Calculate elapsed time
            elapsed_time = int(asyncio.get_event_loop().time() - download_info['start_time'])
            
            # Create message text
            text = f"⏳ <b>Загрузка видео</b>\n\n"
            text += f"📺 <b>Платформа:</b> {video_info.get('platform', 'Unknown')}\n"
            text += f"🎬 <b>Название:</b> {video_info.get('title', 'Unknown')}\n"
            text += f"⏱️ <b>Длительность:</b> {video_info.get('duration', 'Unknown')}\n\n"
            text += f"📊 <b>Прогресс:</b> {progress}%\n"
            text += f"{progress_bar}\n\n"
            text += f"🔄 <b>Статус:</b> {status}\n"
            text += f"⏰ <b>Время:</b> {elapsed_time}с"
            
            # Create cancel button
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="❌ Отменить", callback_data=f"cancel_{request_id}")]
            ])
            
            # Update message
            await message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error updating progress message: {e}")
    
    def _create_progress_bar(self, progress: int, length: int = 10) -> str:
        """Create a visual progress bar."""
        filled = int(progress / 100 * length)
        empty = length - filled
        
        bar = "█" * filled + "░" * empty
        return f"[{bar}]"
    
    def get_active_downloads(self) -> Dict[str, Dict[str, Any]]:
        """Get all active downloads."""
        return self.active_downloads.copy()
    
    def cleanup_old_downloads(self, max_age: int = 3600) -> None:
        """Clean up old download entries."""
        current_time = asyncio.get_event_loop().time()
        
        to_remove = []
        for request_id, download_info in self.active_downloads.items():
            if current_time - download_info['start_time'] > max_age:
                to_remove.append(request_id)
        
        for request_id in to_remove:
            del self.active_downloads[request_id]
            logger.info(f"Cleaned up old download: {request_id}")


# Global progress tracker instance
progress_tracker = ProgressTracker()
