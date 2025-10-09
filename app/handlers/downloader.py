"""
Download handler for SaveVideoBot.
Handles video download requests and processing.
"""

import os
import re
from typing import Optional
from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.filters import Command
from aiogram.exceptions import TelegramRetryAfter

from app.config import settings
from app.services.video_downloader import video_downloader
from app.services.db import db_service
from app.services.limiter import rate_limiter
from app.services.metrics import metrics_service
from app.celery_app import download_video_task
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = Router()

# URL regex pattern
URL_PATTERN = re.compile(
    r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
)


@router.message(Command("download"))
async def download_command(message: Message):
    """Handle /download command with URL."""
    if not message.text or len(message.text.split()) < 2:
        await message.answer(
            "❌ <b>Использование:</b> /download &lt;ссылка_на_видео&gt;\n\n"
            "Пример: /download https://www.youtube.com/watch?v=...",
            parse_mode="HTML"
        )
        return
    
    # Extract URL from command
    url = message.text.split()[1]
    await process_download_request(message, url)


@router.message(F.text.regexp(URL_PATTERN))
async def handle_url_message(message: Message):
    """Handle messages containing URLs."""
    # Extract URL from message
    urls = URL_PATTERN.findall(message.text)
    if not urls:
        return
    
    # Use first URL found
    url = urls[0]
    await process_download_request(message, url)


async def process_download_request(message: Message, url: str):
    """Process download request for given URL."""
    user = message.from_user
    
    try:
        # Validate URL
        is_valid, error_msg = video_downloader.validate_url(url)
        if not is_valid:
            await message.answer(f"❌ {error_msg}")
            return
        
        # Check if URL is supported
        if not video_downloader.is_supported_url(url):
            await message.answer(
                "⚠️ <b>Платформа не поддерживается</b>\n\n"
                "Используйте /supported для просмотра списка поддерживаемых платформ.",
                parse_mode="HTML"
            )
            return
        
        # Check rate limit
        is_allowed, rate_info = await rate_limiter.is_allowed(user.id)
        if not is_allowed:
            retry_after = rate_info.get('retry_after', 60)
            await message.answer(
                f"⏱️ <b>Превышен лимит запросов</b>\n\n"
                f"Попробуйте снова через {retry_after} секунд.\n"
                f"Лимит: {rate_info['limit']} запросов в минуту.",
                parse_mode="HTML"
            )
            
            # Record rate limit hit
            metrics_service.record_rate_limit_hit(user.id)
            return
        
        # Detect platform
        platform = video_downloader.detect_platform(url)
        
        # Create download request in database
        request = await db_service.create_download_request(
            user_id=user.id,
            link=url,
            username=user.username,
            platform=platform
        )
        
        # Record metrics
        metrics_service.record_download_request(platform or "unknown", "pending")
        
        # Send initial response
        loading_message = await message.answer(
            f"⏳ <b>Получаю информацию о видео...</b>\n\n"
            f"🔗 <b>Ссылка:</b> {url}\n"
            f"📺 <b>Платформа:</b> {platform or 'Определяется...'}\n"
            f"⏱️ <b>Статус:</b> Анализ ссылки\n\n"
            f"Пожалуйста, подождите...",
            parse_mode="HTML"
        )
        
        # Get video info for preview
        try:
            # Check cache first
            from app.services.cache import cache_service
            video_info = await cache_service.get_video_info(url)
            
            if not video_info:
                video_info = await video_downloader.get_video_info(url)
                if video_info:
                    # Cache the video info
                    await cache_service.set_video_info(url, video_info)
            
            if video_info:
                # Update message with video info
                info_text = f"📹 <b>{video_info.get('title', 'Unknown Title')}</b>\n\n"
                info_text += f"👤 <b>Автор:</b> {video_info.get('uploader', 'Unknown')}\n"
                
                if video_info.get('duration'):
                    duration = video_info['duration']
                    minutes, seconds = divmod(duration, 60)
                    info_text += f"⏱️ <b>Длительность:</b> {int(minutes)}:{int(seconds):02d}\n"
                
                if video_info.get('view_count'):
                    view_count = video_info['view_count']
                    if view_count >= 1000000:
                        info_text += f"👀 <b>Просмотры:</b> {view_count/1000000:.1f}M\n"
                    elif view_count >= 1000:
                        info_text += f"👀 <b>Просмотры:</b> {view_count/1000:.1f}K\n"
                    else:
                        info_text += f"👀 <b>Просмотры:</b> {view_count}\n"
                
                info_text += f"\n🔗 <b>Ссылка:</b> {url}\n"
                info_text += f"📺 <b>Платформа:</b> {platform}\n"
                info_text += f"⏳ <b>Статус:</b> Загружается...\n\n"
                
                # Show quality selector with preview
                from app.handlers.quality_selector import show_quality_selector
                await show_quality_selector(loading_message, video_info, str(request.id))
                return
            else:
                # Fallback to simple message
                await loading_message.edit_text(
                    f"⏳ <b>Загружаю видео...</b>\n\n"
                    f"🔗 <b>Ссылка:</b> {url}\n"
                    f"📺 <b>Платформа:</b> {platform}\n"
                    f"⏱️ <b>Статус:</b> Загружается...\n\n"
                    f"Пожалуйста, подождите...",
                    parse_mode="HTML"
                )
        
        except Exception as e:
            logger.error(f"Failed to get video info for {url}: {e}")
            # Continue with download even if info failed
        
        # Start background download task
        try:
            task = download_video_task.delay(
                request_id=str(request.id),
                url=url,
                user_id=user.id,
                format_type="video",
                quality="best"
            )
            
            logger.info(f"Started download task {task.id} for request {request.id}")
            
        except Exception as e:
            logger.error(f"Failed to start download task: {e}")
            await loading_message.edit_text(
                "❌ <b>Ошибка при запуске загрузки</b>\n\n"
                "Попробуйте позже или обратитесь к администратору.",
                parse_mode="HTML"
            )
            
            # Update request status
            await db_service.update_download_request(
                str(request.id),
                status="failed",
                error_message=str(e)
            )
    
    except TelegramRetryAfter as e:
        logger.warning(f"Telegram rate limit for user {user.id}: {e}")
        await message.answer(
            f"⏱️ <b>Слишком много запросов</b>\n\n"
            f"Попробуйте снова через {e.retry_after} секунд.",
            parse_mode="HTML"
        )
    
    except Exception as e:
        logger.error(f"Unexpected error processing download request: {e}")
        await message.answer(
            "❌ <b>Произошла ошибка</b>\n\n"
            "Попробуйте позже или обратитесь к администратору.",
            parse_mode="HTML"
        )


@router.callback_query(F.data.startswith("format_"))
async def handle_format_selection(callback_query: CallbackQuery):
    """Handle format selection callback."""
    try:
        # Parse callback data: format_{request_id}_{format_type}_{quality}
        parts = callback_query.data.split("_")
        if len(parts) < 4:
            await callback_query.answer("❌ Неверный формат запроса")
            return
        
        request_id = parts[1]
        format_type = parts[2]
        quality = parts[3]
        
        # Get request from database
        request = await db_service.get_download_request(request_id)
        if not request:
            await callback_query.answer("❌ Запрос не найден")
            return
        
        # Check if request is still pending
        if request.status != "pending":
            await callback_query.answer("❌ Запрос уже обрабатывается")
            return
        
        # Update message
        await callback_query.message.edit_text(
            f"⏳ <b>Загружаю {format_type}...</b>\n\n"
            f"🔗 <b>Ссылка:</b> {request.link}\n"
            f"📺 <b>Платформа:</b> {request.platform}\n"
            f"🎯 <b>Формат:</b> {format_type} ({quality})\n"
            f"⏱️ <b>Статус:</b> Загружается...\n\n"
            f"Пожалуйста, подождите...",
            parse_mode="HTML"
        )
        
        # Start download task with selected format
        task = download_video_task.delay(
            request_id=request_id,
            url=request.link,
            user_id=request.user_id,
            format_type=format_type,
            quality=quality
        )
        
        logger.info(f"Started download task {task.id} for request {request_id} with format {format_type}/{quality}")
        await callback_query.answer(f"✅ Загрузка {format_type} начата!")
    
    except Exception as e:
        logger.error(f"Error handling format selection: {e}")
        await callback_query.answer("❌ Ошибка при выборе формата")


async def send_download_result(user_id: int, request_id: str, success: bool, result: Optional[dict] = None, error: Optional[str] = None):
    """Send download result to user."""
    from app.bot import bot
    
    try:
        if success and result:
            # Send file to user
            file_path = result.get('file_path')
            filename = result.get('filename', 'video')
            file_size = result.get('file_size', 0)
            
            if file_path and os.path.exists(file_path):
                # Format file size
                if file_size >= 1024 * 1024 * 1024:
                    size_str = f"{file_size / (1024 * 1024 * 1024):.1f} GB"
                elif file_size >= 1024 * 1024:
                    size_str = f"{file_size / (1024 * 1024):.1f} MB"
                elif file_size >= 1024:
                    size_str = f"{file_size / 1024:.1f} KB"
                else:
                    size_str = f"{file_size} bytes"
                
                # Determine file type
                format_type = result.get('format_type', 'video')
                if format_type == 'audio':
                    caption = f"🎵 <b>Аудио загружено!</b>\n\n📁 Размер: {size_str}"
                else:
                    caption = f"🎥 <b>Видео загружено!</b>\n\n📁 Размер: {size_str}"
                
                # Send file
                with open(file_path, 'rb') as file:
                    if format_type == 'audio':
                        await bot.send_audio(
                            chat_id=user_id,
                            audio=file,
                            caption=caption,
                            parse_mode="HTML"
                        )
                    else:
                        await bot.send_video(
                            chat_id=user_id,
                            video=file,
                            caption=caption,
                            parse_mode="HTML"
                        )
                
                # Clean up file
                os.unlink(file_path)
                logger.info(f"Sent {format_type} file to user {user_id}")
            
            else:
                await bot.send_message(
                    chat_id=user_id,
                    text="❌ <b>Файл не найден</b>\n\nПопробуйте загрузить снова.",
                    parse_mode="HTML"
                )
        
        else:
            # Send error message
            error_msg = error or "Неизвестная ошибка"
            await bot.send_message(
                chat_id=user_id,
                text=f"❌ <b>Ошибка загрузки</b>\n\n{error_msg}",
                parse_mode="HTML"
            )
    
    except Exception as e:
        logger.error(f"Failed to send download result to user {user_id}: {e}")
        try:
            await bot.send_message(
                chat_id=user_id,
                text="❌ <b>Ошибка при отправке файла</b>\n\nПопробуйте позже.",
                parse_mode="HTML"
            )
        except:
            pass  # If we can't even send error message, just log it
