"""
Start command handler for SaveVideoBot.
"""

from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart, Command

from app.config import settings, SUPPORTED_PLATFORMS
from app.utils.logger import get_logger
from app.utils.admin import is_admin
from app.services.db import db_service

logger = get_logger(__name__)
router = Router()


@router.message(CommandStart())
async def start_command(message: Message):
    """Handle /start command."""
    user = message.from_user
    logger.info(f"User {user.id} ({user.username}) started the bot")
    
    # Save or update user in database
    try:
        await db_service.create_or_update_user(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name
        )
    except Exception as e:
        logger.error(f"Failed to save user {user.id}: {e}")
    
    # Create welcome message
    welcome_text = f"""
🎬 <b>Добро пожаловать в SaveVideoBot!</b>

Я помогу вам скачать видео и аудио с популярных платформ:

📺 <b>Поддерживаемые платформы:</b>
• YouTube
• TikTok  
• Instagram
• Twitter/X
• Facebook
• Reddit
• Vimeo
• Dailymotion
• Twitch
• Bilibili
• VKontakte

🚀 <b>Как использовать:</b>
Просто отправьте мне ссылку на видео, и я скачаю его для вас!

⚙️ <b>Доступные команды:</b>
/start - Показать это сообщение
/help - Справка по использованию
/stats - Ваша статистика
/supported - Список поддерживаемых платформ

⚠️ <b>Ограничения:</b>
• Максимальный размер файла: 500MB
• Лимит запросов: {settings.rate_limit_requests} в минуту
• Файлы удаляются через 15 минут

Начните с отправки ссылки на видео! 🎥
"""
    
    # Create inline keyboard with help button
    keyboard_buttons = [
        [InlineKeyboardButton(text="📋 Список платформ", callback_data="supported_platforms")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="user_stats")]
    ]
    
    # Add admin tools button if user is admin
    if is_admin(user.id):
        keyboard_buttons.append([InlineKeyboardButton(text="🛠 Административные инструменты", callback_data="admin_tools")])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await message.answer(welcome_text, reply_markup=keyboard, parse_mode="HTML")


@router.message(Command("help"))
async def help_command(message: Message):
    """Handle /help command."""
    help_text = """
❓ <b>Справка по использованию SaveVideoBot</b>

<b>Основные команды:</b>
• Отправьте ссылку на видео для скачивания
• Используйте /stats для просмотра статистики
• Используйте /supported для списка платформ

<b>Поддерживаемые форматы:</b>
• Видео (MP4, WebM, etc.)
• Аудио (MP3, M4A, etc.)

<b>Примеры ссылок:</b>
• https://www.youtube.com/watch?v=...
• https://www.tiktok.com/@user/video/...
• https://www.instagram.com/p/...
• https://twitter.com/user/status/...

<b>Ограничения:</b>
• Максимальный размер: 500MB
• Лимит: {settings.rate_limit_requests} запросов в минуту
• Файлы хранятся 15 минут

<b>Поддержка:</b>
Если у вас возникли проблемы, обратитесь к администратору.
"""
    
    await message.answer(help_text, parse_mode="HTML")


@router.message(Command("supported"))
async def supported_command(message: Message):
    """Handle /supported command."""
    platforms_text = "📺 <b>Поддерживаемые платформы:</b>\n\n"
    
    for domain, name in SUPPORTED_PLATFORMS.items():
        platforms_text += f"• {name} ({domain})\n"
    
    platforms_text += "\n💡 <b>Совет:</b> Просто отправьте ссылку на видео с любой из этих платформ!"
    
    await message.answer(platforms_text, parse_mode="HTML")


@router.message(Command("stats"))
async def stats_command(message: Message):
    """Handle /stats command."""
    user = message.from_user
    
    # Get user stats from database
    from app.services.db import db_service
    from app.services.limiter import rate_limiter
    
    try:
        # Get user's recent requests
        user_requests = await db_service.get_user_requests(user.id, limit=5)
        
        # Get rate limit info
        rate_info = await rate_limiter.get_user_stats(user.id)
        
        stats_text = f"📊 <b>Ваша статистика</b>\n\n"
        stats_text += f"👤 <b>Пользователь:</b> {user.first_name}"
        if user.username:
            stats_text += f" (@{user.username})"
        stats_text += f"\n🆔 <b>ID:</b> {user.id}\n\n"
        
        if user_requests:
            stats_text += f"📥 <b>Последние загрузки:</b>\n"
            for request in user_requests:
                status_emoji = {
                    "completed": "✅",
                    "failed": "❌",
                    "processing": "⏳",
                    "pending": "⏳"
                }.get(request.status, "❓")
                
                platform = request.platform or "Unknown"
                title = request.title or "Unknown Title"
                if len(title) > 30:
                    title = title[:30] + "..."
                
                stats_text += f"{status_emoji} {platform}: {title}\n"
        else:
            stats_text += "📥 <b>Загрузки:</b> Пока нет\n"
        
        stats_text += f"\n⏱️ <b>Лимит запросов:</b>\n"
        stats_text += f"• Использовано: {rate_info['used']}/{rate_info['limit']}\n"
        stats_text += f"• Осталось: {rate_info['remaining']}\n"
        stats_text += f"• Сброс через: {rate_info['reset_time']} сек\n"
        
    except Exception as e:
        logger.error(f"Failed to get stats for user {user.id}: {e}")
        stats_text = "❌ Не удалось получить статистику. Попробуйте позже."
    
    await message.answer(stats_text, parse_mode="HTML")


@router.callback_query(F.data == "supported_platforms")
async def supported_platforms_callback(callback_query):
    """Handle supported platforms callback."""
    platforms_text = "📺 <b>Поддерживаемые платформы:</b>\n\n"
    
    for domain, name in SUPPORTED_PLATFORMS.items():
        platforms_text += f"• {name} ({domain})\n"
    
    platforms_text += "\n💡 <b>Совет:</b> Просто отправьте ссылку на видео с любой из этих платформ!"
    
    await callback_query.message.edit_text(platforms_text, parse_mode="HTML")
    await callback_query.answer()


@router.callback_query(F.data == "help")
async def help_callback(callback_query):
    """Handle help callback."""
    help_text = """
❓ <b>Справка по использованию SaveVideoBot</b>

<b>Основные команды:</b>
• Отправьте ссылку на видео для скачивания
• Используйте /stats для просмотра статистики
• Используйте /supported для списка платформ

<b>Поддерживаемые форматы:</b>
• Видео (MP4, WebM, etc.)
• Аудио (MP3, M4A, etc.)

<b>Примеры ссылок:</b>
• https://www.youtube.com/watch?v=...
• https://www.tiktok.com/@user/video/...
• https://www.instagram.com/p/...
• https://twitter.com/user/status/...

<b>Ограничения:</b>
• Максимальный размер: 500MB
• Лимит: {settings.rate_limit_requests} запросов в минуту
• Файлы хранятся 15 минут

<b>Поддержка:</b>
Если у вас возникли проблемы, обратитесь к администратору.
"""
    
    await callback_query.message.edit_text(help_text, parse_mode="HTML")
    await callback_query.answer()


@router.callback_query(F.data == "user_stats")
async def user_stats_callback(callback_query):
    """Handle user stats callback."""
    user = callback_query.from_user
    
    # Get user stats from database
    from app.services.db import db_service
    from app.services.limiter import rate_limiter
    
    try:
        # Get user's recent requests
        user_requests = await db_service.get_user_requests(user.id, limit=5)
        
        # Get rate limit info
        rate_info = await rate_limiter.get_user_stats(user.id)
        
        stats_text = f"📊 <b>Ваша статистика</b>\n\n"
        stats_text += f"👤 <b>Пользователь:</b> {user.first_name}"
        if user.username:
            stats_text += f" (@{user.username})"
        stats_text += f"\n🆔 <b>ID:</b> {user.id}\n\n"
        
        if user_requests:
            stats_text += f"📥 <b>Последние загрузки:</b>\n"
            for request in user_requests:
                status_emoji = {
                    "completed": "✅",
                    "failed": "❌",
                    "processing": "⏳",
                    "pending": "⏳"
                }.get(request.status, "❓")
                
                platform = request.platform or "Unknown"
                title = request.title or "Unknown Title"
                if len(title) > 30:
                    title = title[:30] + "..."
                
                stats_text += f"{status_emoji} {platform}: {title}\n"
        else:
            stats_text += "📥 <b>Загрузки:</b> Пока нет\n"
        
        stats_text += f"\n⏱️ <b>Лимит запросов:</b>\n"
        stats_text += f"• Использовано: {rate_info['used']}/{rate_info['limit']}\n"
        stats_text += f"• Осталось: {rate_info['remaining']}\n"
        stats_text += f"• Сброс через: {rate_info['reset_time']} сек\n"
        
    except Exception as e:
        logger.error(f"Failed to get stats for user {user.id}: {e}")
        stats_text = "❌ Не удалось получить статистику. Попробуйте позже."
    
    await callback_query.message.edit_text(stats_text, parse_mode="HTML")
    await callback_query.answer()


@router.callback_query(F.data == "admin_tools")
async def admin_tools_callback(callback_query):
    """Handle admin tools callback."""
    user = callback_query.from_user
    
    if not is_admin(user.id):
        await callback_query.answer("❌ У вас нет прав администратора")
        return
    
    # Create admin tools keyboard
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Отправить сообщение всем пользователям", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="📊 Статистика бота", callback_data="admin_stats")],
        [InlineKeyboardButton(text="👥 Управление пользователями", callback_data="admin_users")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_start")]
    ])
    
    admin_text = """
🛠 <b>Административные инструменты</b>

Выберите действие:
"""
    
    await callback_query.message.edit_text(admin_text, reply_markup=keyboard, parse_mode="HTML")
    await callback_query.answer()


@router.callback_query(F.data == "back_to_start")
async def back_to_start_callback(callback_query):
    """Handle back to start callback."""
    user = callback_query.from_user
    
    # Recreate start menu
    welcome_text = f"""
🎬 <b>Добро пожаловать в SaveVideoBot!</b>

Я помогу вам скачать видео и аудио с популярных платформ:

📺 <b>Поддерживаемые платформы:</b>
• YouTube
• TikTok  
• Instagram
• Twitter/X
• Facebook
• Reddit
• Vimeo
• Dailymotion
• Twitch
• Bilibili
• VKontakte

🚀 <b>Как использовать:</b>
Просто отправьте мне ссылку на видео, и я скачаю его для вас!

⚙️ <b>Доступные команды:</b>
/start - Показать это сообщение
/help - Справка по использованию
/stats - Ваша статистика
/supported - Список поддерживаемых платформ

⚠️ <b>Ограничения:</b>
• Максимальный размер файла: 500MB
• Лимит запросов: {settings.rate_limit_requests} в минуту
• Файлы удаляются через 15 минут

Начните с отправки ссылки на видео! 🎥
"""
    
    # Create inline keyboard with help button
    keyboard_buttons = [
        [InlineKeyboardButton(text="📋 Список платформ", callback_data="supported_platforms")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="user_stats")]
    ]
    
    # Add admin tools button if user is admin
    if is_admin(user.id):
        keyboard_buttons.append([InlineKeyboardButton(text="🛠 Административные инструменты", callback_data="admin_tools")])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await callback_query.message.edit_text(welcome_text, reply_markup=keyboard, parse_mode="HTML")
    await callback_query.answer()
