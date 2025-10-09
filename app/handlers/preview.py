"""
Video preview handler for SaveVideoBot.
Provides video thumbnails and preview information.
"""

from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.filters import Command

from app.utils.logger import get_logger
from app.services.video_downloader import video_downloader
from app.services.cache import cache_service
from app.utils.notifications import notification_manager

logger = get_logger(__name__)
router = Router()


@router.callback_query(F.data.startswith("preview_"))
async def handle_preview_request(callback_query: CallbackQuery):
    """Handle video preview request."""
    user = callback_query.from_user
    
    try:
        # Parse callback data: preview_<request_id>
        request_id = callback_query.data.split('_', 1)[1]
        
        # Get video info from cache or download
        video_info = await get_video_preview_info(request_id)
        
        if not video_info:
            await callback_query.answer("❌ Не удалось получить информацию о видео")
            return
        
        # Send preview message
        await send_video_preview(callback_query.message, video_info, request_id)
        await callback_query.answer()
        
    except Exception as e:
        logger.error(f"Error handling preview request: {e}")
        await callback_query.answer("❌ Ошибка при получении превью")


async def get_video_preview_info(request_id: str) -> dict:
    """Get video preview information."""
    try:
        # Try to get from cache first
        cached_info = await cache_service.get_video_info(request_id)
        if cached_info:
            return cached_info
        
        # If not in cache, we need to get the URL from the request
        # This would require database lookup in real implementation
        # For now, return None
        return None
        
    except Exception as e:
        logger.error(f"Error getting video preview info: {e}")
        return None


async def send_video_preview(message: Message, video_info: dict, request_id: str):
    """Send video preview with thumbnail and information."""
    try:
        # Create preview text
        preview_text = f"🎬 <b>Превью видео</b>\n\n"
        preview_text += f"📺 <b>Платформа:</b> {video_info.get('platform', 'Unknown')}\n"
        preview_text += f"🎬 <b>Название:</b> {video_info.get('title', 'Unknown')}\n"
        preview_text += f"👤 <b>Автор:</b> {video_info.get('uploader', 'Unknown')}\n"
        preview_text += f"⏱️ <b>Длительность:</b> {video_info.get('duration', 'Unknown')}\n"
        preview_text += f"👀 <b>Просмотры:</b> {video_info.get('view_count', 'Unknown')}\n"
        preview_text += f"👍 <b>Лайки:</b> {video_info.get('like_count', 'Unknown')}\n"
        preview_text += f"📅 <b>Дата загрузки:</b> {video_info.get('upload_date', 'Unknown')}\n\n"
        
        # Add description if available
        description = video_info.get('description', '')
        if description:
            # Truncate description if too long
            if len(description) > 200:
                description = description[:200] + "..."
            preview_text += f"📝 <b>Описание:</b>\n{description}\n\n"
        
        # Create action buttons
        keyboard_buttons = [
            [
                InlineKeyboardButton(text="🎬 Скачать видео", callback_data=f"quality_{request_id}_video_best"),
                InlineKeyboardButton(text="🎵 Скачать аудио", callback_data=f"quality_{request_id}_audio_best")
            ],
            [
                InlineKeyboardButton(text="📊 Выбрать качество", callback_data=f"quality_menu_{request_id}"),
                InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_download")
            ]
        ]
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        # Send thumbnail if available
        thumbnail_url = video_info.get('thumbnail')
        if thumbnail_url:
            try:
                await message.answer_photo(
                    photo=thumbnail_url,
                    caption=preview_text,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
                return
            except Exception as e:
                logger.warning(f"Failed to send thumbnail: {e}")
        
        # Fallback to text message
        await message.edit_text(preview_text, reply_markup=keyboard, parse_mode="HTML")
        
    except Exception as e:
        logger.error(f"Error sending video preview: {e}")
        await notification_manager.send_error(
            message, 
            'server_error',
            error="Не удалось отправить превью видео"
        )


@router.callback_query(F.data.startswith("quality_menu_"))
async def handle_quality_menu(callback_query: CallbackQuery):
    """Handle quality selection menu."""
    try:
        request_id = callback_query.data.split('_', 2)[2]
        
        # Create quality selection menu
        keyboard_buttons = [
            [
                InlineKeyboardButton(text="🎬 Видео 1080p", callback_data=f"quality_{request_id}_video_best"),
                InlineKeyboardButton(text="🎬 Видео 720p", callback_data=f"quality_{request_id}_video_720p")
            ],
            [
                InlineKeyboardButton(text="🎬 Видео 480p", callback_data=f"quality_{request_id}_video_480p"),
                InlineKeyboardButton(text="🎬 Видео 360p", callback_data=f"quality_{request_id}_video_360p")
            ],
            [
                InlineKeyboardButton(text="🎵 Аудио MP3", callback_data=f"quality_{request_id}_audio_best"),
                InlineKeyboardButton(text="🎵 Аудио M4A", callback_data=f"quality_{request_id}_audio_m4a")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data=f"preview_{request_id}")
            ]
        ]
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await callback_query.message.edit_text(
            "📊 <b>Выберите качество загрузки</b>\n\n"
            "🎬 <b>Видео:</b> Выберите разрешение\n"
            "🎵 <b>Аудио:</b> Выберите формат\n\n"
            "💡 <b>Совет:</b> Более высокое качество = больший размер файла",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
        await callback_query.answer()
        
    except Exception as e:
        logger.error(f"Error handling quality menu: {e}")
        await callback_query.answer("❌ Ошибка при отображении меню качества")


@router.callback_query(F.data.startswith("show_info_"))
async def handle_show_info(callback_query: CallbackQuery):
    """Handle show detailed info request."""
    try:
        request_id = callback_query.data.split('_', 2)[2]
        
        # Get detailed video info
        video_info = await get_video_preview_info(request_id)
        
        if not video_info:
            await callback_query.answer("❌ Информация недоступна")
            return
        
        # Create detailed info text
        info_text = f"📋 <b>Подробная информация</b>\n\n"
        info_text += f"🔗 <b>URL:</b> {video_info.get('webpage_url', 'N/A')}\n"
        info_text += f"🆔 <b>ID:</b> {video_info.get('id', 'N/A')}\n"
        info_text += f"📺 <b>Платформа:</b> {video_info.get('platform', 'N/A')}\n"
        info_text += f"🎬 <b>Название:</b> {video_info.get('title', 'N/A')}\n"
        info_text += f"👤 <b>Автор:</b> {video_info.get('uploader', 'N/A')}\n"
        info_text += f"⏱️ <b>Длительность:</b> {video_info.get('duration', 'N/A')} сек\n"
        info_text += f"👀 <b>Просмотры:</b> {video_info.get('view_count', 'N/A')}\n"
        info_text += f"👍 <b>Лайки:</b> {video_info.get('like_count', 'N/A')}\n"
        info_text += f"💬 <b>Комментарии:</b> {video_info.get('comment_count', 'N/A')}\n"
        info_text += f"📅 <b>Дата загрузки:</b> {video_info.get('upload_date', 'N/A')}\n"
        info_text += f"🏷️ <b>Теги:</b> {', '.join(video_info.get('tags', [])[:5])}\n"
        
        # Add formats info
        formats = video_info.get('formats', [])
        if formats:
            info_text += f"\n📊 <b>Доступные форматы:</b>\n"
            for fmt in formats[:5]:  # Show first 5 formats
                ext = fmt.get('ext', 'unknown')
                res = fmt.get('resolution', 'unknown')
                size = fmt.get('filesize', 0)
                size_str = notification_manager.format_file_size(size) if size else 'unknown'
                info_text += f"• {ext.upper()} {res} ({size_str})\n"
        
        # Create back button
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data=f"preview_{request_id}")]
        ])
        
        await callback_query.message.edit_text(
            info_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
        await callback_query.answer()
        
    except Exception as e:
        logger.error(f"Error handling show info: {e}")
        await callback_query.answer("❌ Ошибка при отображении информации")
