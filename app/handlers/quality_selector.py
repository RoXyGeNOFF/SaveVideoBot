"""
Quality selector handler for SaveVideoBot.
Allows users to choose video/audio quality and format.
"""

from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.filters import Command

from app.utils.logger import get_logger
from app.services.video_downloader import video_downloader
from app.services.db import db_service
from app.services.limiter import rate_limiter
from app.services.metrics import metrics_service

logger = get_logger(__name__)
router = Router()

# Store video info for quality selection
video_info_cache = {}


@router.callback_query(F.data.startswith("quality_"))
async def handle_quality_selection(callback_query: CallbackQuery):
    """Handle quality selection callback."""
    user = callback_query.from_user
    data = callback_query.data
    
    try:
        # Parse callback data: quality_<request_id>_<format_type>_<quality>
        parts = data.split('_')
        if len(parts) < 4:
            await callback_query.answer("❌ Неверный формат данных")
            return
        
        request_id = parts[1]
        format_type = parts[2]  # video or audio
        quality = parts[3]
        
        # Get cached video info
        if request_id not in video_info_cache:
            await callback_query.answer("❌ Информация о видео устарела")
            return
        
        video_info = video_info_cache[request_id]
        url = video_info['url']
        
        # Check rate limit
        is_allowed, rate_info = await rate_limiter.is_allowed(user.id)
        if not is_allowed:
            retry_after = rate_info.get('retry_after', 60)
            await callback_query.answer(
                f"⏱️ Превышен лимит запросов. Попробуйте через {retry_after} сек.",
                show_alert=True
            )
            return
        
        # Update loading message
        await callback_query.message.edit_text(
            f"⏳ <b>Загружаю {format_type}...</b>\n\n"
            f"📺 <b>Платформа:</b> {video_info.get('platform', 'Unknown')}\n"
            f"🎬 <b>Название:</b> {video_info.get('title', 'Unknown')}\n"
            f"⏱️ <b>Длительность:</b> {video_info.get('duration', 'Unknown')}\n"
            f"📊 <b>Качество:</b> {quality}\n\n"
            f"Пожалуйста, подождите...",
            parse_mode="HTML"
        )
        
        # Start download task
        from app.celery_app import download_video_task
        task = download_video_task.delay(
            url=url,
            user_id=user.id,
            format_type=format_type,
            quality=quality,
            request_id=request_id
        )
        
        # Update database
        await db_service.update_download_request(
            request_id=request_id,
            status="processing",
            format_type=format_type,
            quality=quality
        )
        
        # Record metrics
        metrics_service.record_download_request(
            video_info.get('platform', 'unknown'),
            "processing"
        )
        
        await callback_query.answer("✅ Загрузка начата!")
        
        # Clean up cache
        if request_id in video_info_cache:
            del video_info_cache[request_id]
    
    except Exception as e:
        logger.error(f"Error handling quality selection: {e}")
        await callback_query.answer("❌ Ошибка при выборе качества")


async def show_quality_selector(message: Message, video_info: dict, request_id: str):
    """Show quality selection keyboard."""
    try:
        # Cache video info
        video_info_cache[request_id] = video_info
        
        # Create quality selection keyboard
        keyboard_buttons = []
        
        # Video quality options
        video_qualities = [
            ("🎬 Видео (1080p)", f"quality_{request_id}_video_best"),
            ("🎬 Видео (720p)", f"quality_{request_id}_video_720p"),
            ("🎬 Видео (480p)", f"quality_{request_id}_video_480p"),
            ("🎬 Видео (360p)", f"quality_{request_id}_video_360p"),
        ]
        
        # Audio quality options
        audio_qualities = [
            ("🎵 Аудио (MP3)", f"quality_{request_id}_audio_best"),
            ("🎵 Аудио (M4A)", f"quality_{request_id}_audio_m4a"),
        ]
        
        # Add video quality buttons
        for text, callback_data in video_qualities:
            keyboard_buttons.append([InlineKeyboardButton(text=text, callback_data=callback_data)])
        
        # Add audio quality buttons
        for text, callback_data in audio_qualities:
            keyboard_buttons.append([InlineKeyboardButton(text=text, callback_data=callback_data)])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        # Create info message
        info_text = f"🎬 <b>Найдено видео!</b>\n\n"
        info_text += f"📺 <b>Платформа:</b> {video_info.get('platform', 'Unknown')}\n"
        info_text += f"🎬 <b>Название:</b> {video_info.get('title', 'Unknown')}\n"
        info_text += f"⏱️ <b>Длительность:</b> {video_info.get('duration', 'Unknown')}\n"
        info_text += f"👤 <b>Автор:</b> {video_info.get('uploader', 'Unknown')}\n"
        info_text += f"👀 <b>Просмотры:</b> {video_info.get('view_count', 'Unknown')}\n\n"
        info_text += f"📊 <b>Выберите качество:</b>"
        
        await message.edit_text(info_text, reply_markup=keyboard, parse_mode="HTML")
    
    except Exception as e:
        logger.error(f"Error showing quality selector: {e}")
        await message.edit_text("❌ Ошибка при отображении опций качества")


@router.callback_query(F.data == "cancel_download")
async def cancel_download(callback_query: CallbackQuery):
    """Cancel download request."""
    try:
        await callback_query.message.edit_text(
            "❌ <b>Загрузка отменена</b>\n\n"
            "Вы можете отправить новую ссылку для загрузки.",
            parse_mode="HTML"
        )
        await callback_query.answer("Загрузка отменена")
    except Exception as e:
        logger.error(f"Error canceling download: {e}")
        await callback_query.answer("❌ Ошибка при отмене загрузки")
