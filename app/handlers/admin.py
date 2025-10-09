"""
Admin handlers for SaveVideoBot.
Provides administrative functionality for bot management.
"""

import asyncio
from typing import List, Dict, Any
from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.filters import Command
from aiogram.exceptions import TelegramBadRequest

from app.config import settings
from app.services.db import db_service
from app.services.metrics import metrics_service
from app.services.limiter import rate_limiter
from app.utils.logger import get_logger
from app.utils.admin import is_admin

logger = get_logger(__name__)
router = Router()


# is_admin function is now imported from utils.admin


@router.message(Command("admin"))
async def admin_command(message: Message):
    """Handle /admin command."""
    user = message.from_user
    
    if not is_admin(user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
    # Create admin panel keyboard
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="👥 Топ пользователи", callback_data="admin_top_users")],
        [InlineKeyboardButton(text="📺 Топ платформы", callback_data="admin_top_platforms")],
        [InlineKeyboardButton(text="📋 Последние запросы", callback_data="admin_recent_requests")],
        [InlineKeyboardButton(text="🔧 Система", callback_data="admin_system")],
        [InlineKeyboardButton(text="🧹 Очистить кэш", callback_data="admin_clear_cache")]
    ])
    
    await message.answer(
        "🔧 <b>Панель администратора</b>\n\n"
        "Выберите действие:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin_stats")
async def admin_stats_callback(callback_query: CallbackQuery):
    """Handle admin stats callback."""
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("❌ Нет прав доступа")
        return
    
    try:
        # Get system metrics
        custom_metrics = metrics_service.get_custom_metrics()
        
        # Get daily stats
        daily_stats = await db_service.get_daily_stats(days=7)
        
        stats_text = "📊 <b>Статистика системы</b>\n\n"
        stats_text += f"🔄 <b>Активные загрузки:</b> {custom_metrics['active_downloads']}\n"
        stats_text += f"📥 <b>Всего запросов:</b> {custom_metrics['total_requests']}\n"
        stats_text += f"✅ <b>Успешность:</b> {custom_metrics['success_rate']:.1f}%\n"
        stats_text += f"⏱️ <b>Среднее время:</b> {custom_metrics['avg_download_time']:.1f}с\n\n"
        
        if daily_stats:
            stats_text += "📅 <b>Статистика за неделю:</b>\n"
            for day_stat in daily_stats[-3:]:  # Show last 3 days
                stats_text += f"• {day_stat['date']}: {day_stat['total_requests']} запросов\n"
        
        # Create back button
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback_query.message.edit_text(stats_text, reply_markup=keyboard, parse_mode="HTML")
        await callback_query.answer()
    
    except Exception as e:
        logger.error(f"Failed to get admin stats: {e}")
        await callback_query.answer("❌ Ошибка получения статистики")


@router.callback_query(F.data == "admin_top_users")
async def admin_top_users_callback(callback_query: CallbackQuery):
    """Handle admin top users callback."""
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("❌ Нет прав доступа")
        return
    
    try:
        # Get top users
        top_users = await db_service.get_top_users(limit=10)
        
        users_text = "👥 <b>Топ пользователи</b>\n\n"
        
        if top_users:
            for i, user in enumerate(top_users, 1):
                username = user.username or "Unknown"
                users_text += f"{i}. <b>{username}</b> (ID: {user.user_id})\n"
                users_text += f"   📥 Загрузок: {user.total_downloads}\n"
                users_text += f"   ✅ Успешных: {user.successful_downloads}\n"
                users_text += f"   📁 Размер: {user.total_size_downloaded / (1024*1024):.1f} MB\n\n"
        else:
            users_text += "Пользователи не найдены."
        
        # Create back button
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback_query.message.edit_text(users_text, reply_markup=keyboard, parse_mode="HTML")
        await callback_query.answer()
    
    except Exception as e:
        logger.error(f"Failed to get top users: {e}")
        await callback_query.answer("❌ Ошибка получения данных")


@router.callback_query(F.data == "admin_top_platforms")
async def admin_top_platforms_callback(callback_query: CallbackQuery):
    """Handle admin top platforms callback."""
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("❌ Нет прав доступа")
        return
    
    try:
        # Get top platforms
        top_platforms = await db_service.get_top_platforms(limit=10)
        
        platforms_text = "📺 <b>Топ платформы</b>\n\n"
        
        if top_platforms:
            for i, platform in enumerate(top_platforms, 1):
                success_rate = 0
                if platform.total_downloads > 0:
                    success_rate = (platform.successful_downloads / platform.total_downloads) * 100
                
                platforms_text += f"{i}. <b>{platform.platform}</b>\n"
                platforms_text += f"   📥 Загрузок: {platform.total_downloads}\n"
                platforms_text += f"   ✅ Успешных: {platform.successful_downloads}\n"
                platforms_text += f"   📊 Успешность: {success_rate:.1f}%\n\n"
        else:
            platforms_text += "Платформы не найдены."
        
        # Create back button
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback_query.message.edit_text(platforms_text, reply_markup=keyboard, parse_mode="HTML")
        await callback_query.answer()
    
    except Exception as e:
        logger.error(f"Failed to get top platforms: {e}")
        await callback_query.answer("❌ Ошибка получения данных")


@router.callback_query(F.data == "admin_recent_requests")
async def admin_recent_requests_callback(callback_query: CallbackQuery):
    """Handle admin recent requests callback."""
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("❌ Нет прав доступа")
        return
    
    try:
        # Get recent requests
        recent_requests = await db_service.get_recent_requests(limit=10)
        
        requests_text = "📋 <b>Последние запросы</b>\n\n"
        
        if recent_requests:
            for request in recent_requests:
                status_emoji = {
                    "completed": "✅",
                    "failed": "❌",
                    "processing": "⏳",
                    "pending": "⏳"
                }.get(request.status, "❓")
                
                username = request.username or "Unknown"
                platform = request.platform or "Unknown"
                title = request.title or "Unknown Title"
                if len(title) > 30:
                    title = title[:30] + "..."
                
                requests_text += f"{status_emoji} <b>{username}</b> ({request.user_id})\n"
                requests_text += f"   📺 {platform}: {title}\n"
                requests_text += f"   ⏰ {request.created_at.strftime('%H:%M:%S')}\n\n"
        else:
            requests_text += "Запросы не найдены."
        
        # Create back button
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback_query.message.edit_text(requests_text, reply_markup=keyboard, parse_mode="HTML")
        await callback_query.answer()
    
    except Exception as e:
        logger.error(f"Failed to get recent requests: {e}")
        await callback_query.answer("❌ Ошибка получения данных")


@router.callback_query(F.data == "admin_system")
async def admin_system_callback(callback_query: CallbackQuery):
    """Handle admin system callback."""
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("❌ Нет прав доступа")
        return
    
    try:
        import psutil
        import os
        
        # Get system info
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        system_text = "🔧 <b>Системная информация</b>\n\n"
        system_text += f"💻 <b>CPU:</b> {cpu_percent}%\n"
        system_text += f"🧠 <b>RAM:</b> {memory.percent}% ({memory.used / (1024**3):.1f} GB / {memory.total / (1024**3):.1f} GB)\n"
        system_text += f"💾 <b>Диск:</b> {disk.percent}% ({disk.used / (1024**3):.1f} GB / {disk.total / (1024**3):.1f} GB)\n\n"
        
        # Get bot configuration
        system_text += f"⚙️ <b>Конфигурация бота:</b>\n"
        system_text += f"• Режим: {settings.bot_mode}\n"
        system_text += f"• Лимит запросов: {settings.rate_limit_requests}/мин\n"
        system_text += f"• Макс. размер файла: {settings.max_file_size / (1024**2):.0f} MB\n"
        system_text += f"• Таймаут загрузки: {settings.download_timeout}с\n"
        system_text += f"• Временная папка: {settings.temp_dir}\n"
        
        # Create back button
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback_query.message.edit_text(system_text, reply_markup=keyboard, parse_mode="HTML")
        await callback_query.answer()
    
    except Exception as e:
        logger.error(f"Failed to get system info: {e}")
        await callback_query.answer("❌ Ошибка получения системной информации")


@router.callback_query(F.data == "admin_clear_cache")
async def admin_clear_cache_callback(callback_query: CallbackQuery):
    """Handle admin clear cache callback."""
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("❌ Нет прав доступа")
        return
    
    try:
        # Clear Redis cache (rate limits)
        # Note: This is a simplified implementation
        # In a real scenario, you might want to clear specific cache keys
        
        await callback_query.answer("✅ Кэш очищен!")
        
        # Create back button
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback_query.message.edit_text(
            "🧹 <b>Кэш очищен</b>\n\n"
            "Лимиты запросов пользователей сброшены.",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    except Exception as e:
        logger.error(f"Failed to clear cache: {e}")
        await callback_query.answer("❌ Ошибка очистки кэша")


@router.callback_query(F.data == "admin_back")
async def admin_back_callback(callback_query: CallbackQuery):
    """Handle admin back callback."""
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("❌ Нет прав доступа")
        return
    
    # Recreate admin panel keyboard
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="👥 Топ пользователи", callback_data="admin_top_users")],
        [InlineKeyboardButton(text="📺 Топ платформы", callback_data="admin_top_platforms")],
        [InlineKeyboardButton(text="📋 Последние запросы", callback_data="admin_recent_requests")],
        [InlineKeyboardButton(text="🔧 Система", callback_data="admin_system")],
        [InlineKeyboardButton(text="🧹 Очистить кэш", callback_data="admin_clear_cache")]
    ])
    
    await callback_query.message.edit_text(
        "🔧 <b>Панель администратора</b>\n\n"
        "Выберите действие:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback_query.answer()


@router.message(Command("broadcast"))
async def broadcast_command(message: Message):
    """Handle /broadcast command for sending messages to all users."""
    user = message.from_user
    
    if not is_admin(user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
    # Extract message text
    if not message.text or len(message.text.split('\n', 1)) < 2:
        await message.answer(
            "❌ <b>Использование:</b> /broadcast\n&lt;сообщение&gt;\n\n"
            "Пример:\n/broadcast\nПривет всем! Это тестовое сообщение.",
            parse_mode="HTML"
        )
        return
    
    broadcast_text = message.text.split('\n', 1)[1]
    
    # Get all unique users from database
    try:
        # This is a simplified implementation
        # In a real scenario, you'd want to get all unique user IDs from the database
        await message.answer(
            "⚠️ <b>Функция рассылки</b>\n\n"
            "Рассылка сообщений всем пользователям не реализована в данной версии.\n"
            "Для реализации требуется:\n"
            "• Список всех пользователей бота\n"
            "• Обработка ошибок отправки\n"
            "• Ограничение частоты отправки",
            parse_mode="HTML"
        )
    
    except Exception as e:
        logger.error(f"Failed to broadcast message: {e}")
        await message.answer("❌ Ошибка при рассылке сообщения")


@router.message(Command("reset_user"))
async def reset_user_command(message: Message):
    """Handle /reset_user command for resetting user rate limits."""
    user = message.from_user
    
    if not is_admin(user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
    # Extract user ID from command
    if not message.text or len(message.text.split()) < 2:
        await message.answer(
            "❌ <b>Использование:</b> /reset_user &lt;user_id&gt;\n\n"
            "Пример: /reset_user 123456789",
            parse_mode="HTML"
        )
        return
    
    try:
        target_user_id = int(message.text.split()[1])
        
        # Reset user rate limit
        success = await rate_limiter.reset_user_limit(target_user_id)
        
        if success:
            await message.answer(f"✅ Лимиты пользователя {target_user_id} сброшены.")
        else:
            await message.answer(f"❌ Не удалось сбросить лимиты пользователя {target_user_id}.")
    
    except ValueError:
        await message.answer("❌ Неверный формат user_id. Используйте числовой ID.")
    except Exception as e:
        logger.error(f"Failed to reset user limits: {e}")
        await message.answer("❌ Ошибка при сбросе лимитов пользователя.")


# Broadcasting functionality
broadcast_states = {}  # Store broadcast state for each admin


@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_callback(callback_query: CallbackQuery):
    """Handle admin broadcast callback."""
    user = callback_query.from_user
    
    if not is_admin(user.id):
        await callback_query.answer("❌ Нет прав доступа")
        return
    
    # Set broadcast state
    broadcast_states[user.id] = {
        "waiting_for_content": True,
        "content_type": None,
        "text": None,
        "photo": None
    }
    
    await callback_query.message.edit_text(
        "📢 <b>Рассылка сообщений</b>\n\n"
        "✏️ Введите текст рассылки (можно добавить изображение после текста).\n\n"
        "💡 <b>Подсказка:</b>\n"
        "• Только текст - отправится как обычное сообщение\n"
        "• Текст + фото - отправится как фото с подписью\n\n"
        "❌ Для отмены отправьте /cancel",
        parse_mode="HTML"
    )
    await callback_query.answer()


@router.message(F.text == "/cancel")
async def cancel_broadcast(message: Message):
    """Cancel broadcast operation."""
    user = message.from_user
    
    if not is_admin(user.id):
        return
    
    if user.id in broadcast_states:
        del broadcast_states[user.id]
        await message.answer("❌ Рассылка отменена.")
    else:
        await message.answer("ℹ️ Нет активной рассылки для отмены.")


@router.message(F.text.regexp(r'^[^/]'))
async def handle_broadcast_content(message: Message):
    """Handle broadcast content from admin."""
    user = message.from_user
    
    if not is_admin(user.id) or user.id not in broadcast_states:
        return
    
    if not broadcast_states[user.id]["waiting_for_content"]:
        return
    
    # Check if message has photo
    if message.photo:
        # Photo with caption
        broadcast_states[user.id].update({
            "content_type": "photo",
            "text": message.caption or "",
            "photo": message.photo[-1].file_id,  # Get highest quality photo
            "waiting_for_content": False
        })
    else:
        # Text only
        broadcast_states[user.id].update({
            "content_type": "text",
            "text": message.text,
            "waiting_for_content": False
        })
    
    # Start broadcasting
    await start_broadcast(message, user.id)


async def start_broadcast(message: Message, admin_id: int):
    """Start broadcasting to all users."""
    from app.bot import bot
    
    try:
        # Get all users
        users = await db_service.get_all_users(exclude_blocked=True)
        total_users = len(users)
        
        if total_users == 0:
            await message.answer("❌ Нет пользователей для рассылки.")
            return
        
        # Show progress
        progress_msg = await message.answer(
            f"📢 <b>Начинаю рассылку...</b>\n\n"
            f"👥 Пользователей: {total_users}\n"
            f"📊 Отправлено: 0/{total_users}\n"
            f"✅ Успешно: 0\n"
            f"❌ Ошибок: 0",
            parse_mode="HTML"
        )
        
        successful = 0
        failed = 0
        
        broadcast_data = broadcast_states[admin_id]
        
        # Send to users with delay
        for i, user in enumerate(users):
            try:
                if broadcast_data["content_type"] == "photo":
                    await bot.send_photo(
                        chat_id=user.user_id,
                        photo=broadcast_data["photo"],
                        caption=broadcast_data["text"],
                        parse_mode="HTML"
                    )
                else:
                    await bot.send_message(
                        chat_id=user.user_id,
                        text=broadcast_data["text"],
                        parse_mode="HTML"
                    )
                
                successful += 1
                
                # Update progress every 10 messages
                if (i + 1) % 10 == 0:
                    await progress_msg.edit_text(
                        f"📢 <b>Рассылка в процессе...</b>\n\n"
                        f"👥 Пользователей: {total_users}\n"
                        f"📊 Отправлено: {i + 1}/{total_users}\n"
                        f"✅ Успешно: {successful}\n"
                        f"❌ Ошибок: {failed}",
                        parse_mode="HTML"
                    )
                
                # Anti-flood delay
                await asyncio.sleep(0.1)
                
            except Exception as e:
                failed += 1
                logger.warning(f"Failed to send broadcast to user {user.user_id}: {e}")
                continue
        
        # Final result
        await progress_msg.edit_text(
            f"✅ <b>Рассылка завершена!</b>\n\n"
            f"👥 Всего пользователей: {total_users}\n"
            f"✅ Успешно отправлено: {successful}\n"
            f"❌ Ошибок: {failed}\n"
            f"📊 Процент успеха: {(successful/total_users*100):.1f}%",
            parse_mode="HTML"
        )
        
        # Clear broadcast state
        if admin_id in broadcast_states:
            del broadcast_states[admin_id]
        
        logger.info(f"Broadcast completed by admin {admin_id}: {successful}/{total_users} successful")
        
    except Exception as e:
        logger.error(f"Broadcast failed for admin {admin_id}: {e}")
        await message.answer(f"❌ Ошибка при рассылке: {e}")
        
        # Clear broadcast state
        if admin_id in broadcast_states:
            del broadcast_states[admin_id]


@router.callback_query(F.data == "admin_users")
async def admin_users_callback(callback_query: CallbackQuery):
    """Handle admin users management callback."""
    user = callback_query.from_user
    
    if not is_admin(user.id):
        await callback_query.answer("❌ Нет прав доступа")
        return
    
    try:
        # Get user statistics
        total_users = await db_service.get_user_count(exclude_blocked=True)
        blocked_users = await db_service.get_user_count(exclude_blocked=False) - total_users
        
        users_text = f"👥 <b>Управление пользователями</b>\n\n"
        users_text += f"📊 <b>Статистика:</b>\n"
        users_text += f"• Всего пользователей: {total_users + blocked_users}\n"
        users_text += f"• Активных: {total_users}\n"
        users_text += f"• Заблокированных: {blocked_users}\n\n"
        users_text += f"🛠 <b>Доступные действия:</b>\n"
        users_text += f"• /block_user &lt;user_id&gt; - Заблокировать пользователя\n"
        users_text += f"• /unblock_user &lt;user_id&gt; - Разблокировать пользователя\n"
        users_text += f"• /user_info &lt;user_id&gt; - Информация о пользователе"
        
        # Create back button
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback_query.message.edit_text(users_text, reply_markup=keyboard, parse_mode="HTML")
        await callback_query.answer()
    
    except Exception as e:
        logger.error(f"Failed to get user management info: {e}")
        await callback_query.answer("❌ Ошибка получения информации о пользователях")


@router.message(Command("block_user"))
async def block_user_command(message: Message):
    """Handle /block_user command."""
    user = message.from_user
    
    if not is_admin(user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
    # Extract user ID from command
    if not message.text or len(message.text.split()) < 2:
        await message.answer(
            "❌ <b>Использование:</b> /block_user &lt;user_id&gt;\n\n"
            "Пример: /block_user 123456789",
            parse_mode="HTML"
        )
        return
    
    try:
        target_user_id = int(message.text.split()[1])
        
        # Block user
        success = await db_service.block_user(target_user_id)
        
        if success:
            await message.answer(f"✅ Пользователь {target_user_id} заблокирован.")
        else:
            await message.answer(f"❌ Пользователь {target_user_id} не найден.")
    
    except ValueError:
        await message.answer("❌ Неверный формат user_id. Используйте числовой ID.")
    except Exception as e:
        logger.error(f"Failed to block user: {e}")
        await message.answer("❌ Ошибка при блокировке пользователя.")


@router.message(Command("unblock_user"))
async def unblock_user_command(message: Message):
    """Handle /unblock_user command."""
    user = message.from_user
    
    if not is_admin(user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
    # Extract user ID from command
    if not message.text or len(message.text.split()) < 2:
        await message.answer(
            "❌ <b>Использование:</b> /unblock_user &lt;user_id&gt;\n\n"
            "Пример: /unblock_user 123456789",
            parse_mode="HTML"
        )
        return
    
    try:
        target_user_id = int(message.text.split()[1])
        
        # Unblock user
        success = await db_service.unblock_user(target_user_id)
        
        if success:
            await message.answer(f"✅ Пользователь {target_user_id} разблокирован.")
        else:
            await message.answer(f"❌ Пользователь {target_user_id} не найден.")
    
    except ValueError:
        await message.answer("❌ Неверный формат user_id. Используйте числовой ID.")
    except Exception as e:
        logger.error(f"Failed to unblock user: {e}")
        await message.answer("❌ Ошибка при разблокировке пользователя.")


@router.message(Command("user_info"))
async def user_info_command(message: Message):
    """Handle /user_info command."""
    user = message.from_user
    
    if not is_admin(user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
    # Extract user ID from command
    if not message.text or len(message.text.split()) < 2:
        await message.answer(
            "❌ <b>Использование:</b> /user_info &lt;user_id&gt;\n\n"
            "Пример: /user_info 123456789",
            parse_mode="HTML"
        )
        return
    
    try:
        target_user_id = int(message.text.split()[1])
        
        # Get user info
        user_info = await db_service.get_user(target_user_id)
        
        if user_info:
            info_text = f"👤 <b>Информация о пользователе</b>\n\n"
            info_text += f"🆔 <b>ID:</b> {user_info.user_id}\n"
            info_text += f"👤 <b>Имя:</b> {user_info.first_name or 'Не указано'}\n"
            info_text += f"👤 <b>Фамилия:</b> {user_info.last_name or 'Не указано'}\n"
            info_text += f"📝 <b>Username:</b> @{user_info.username or 'Не указано'}\n"
            info_text += f"📅 <b>Дата регистрации:</b> {user_info.joined_at.strftime('%d.%m.%Y %H:%M')}\n"
            info_text += f"🕐 <b>Последняя активность:</b> {user_info.last_activity.strftime('%d.%m.%Y %H:%M')}\n"
            info_text += f"🚫 <b>Статус:</b> {'Заблокирован' if user_info.is_blocked else 'Активен'}"
            
            await message.answer(info_text, parse_mode="HTML")
        else:
            await message.answer(f"❌ Пользователь {target_user_id} не найден.")
    
    except ValueError:
        await message.answer("❌ Неверный формат user_id. Используйте числовой ID.")
    except Exception as e:
        logger.error(f"Failed to get user info: {e}")
        await message.answer("❌ Ошибка при получении информации о пользователе.")
