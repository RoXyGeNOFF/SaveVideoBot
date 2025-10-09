"""
Notification utilities for SaveVideoBot.
Provides rich notifications and error handling.
"""

from typing import Dict, Any, Optional, List
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from app.utils.logger import get_logger

logger = get_logger(__name__)


class NotificationManager:
    """Manage notifications and error messages."""
    
    def __init__(self):
        self.error_templates = {
            'download_failed': "❌ <b>Ошибка загрузки</b>\n\n{error}\n\nПопробуйте позже или обратитесь к администратору.",
            'unsupported_platform': "⚠️ <b>Платформа не поддерживается</b>\n\nПлатформа {platform} пока не поддерживается.\n\nИспользуйте /supported для просмотра доступных платформ.",
            'rate_limit_exceeded': "⏱️ <b>Превышен лимит запросов</b>\n\nВы можете отправлять {limit} запросов в минуту.\nПопробуйте снова через {retry_after} секунд.",
            'file_too_large': "📏 <b>Файл слишком большой</b>\n\nРазмер файла превышает {max_size}MB.\nПопробуйте выбрать более низкое качество.",
            'network_error': "🌐 <b>Ошибка сети</b>\n\nПроблема с подключением к интернету.\nПроверьте соединение и попробуйте снова.",
            'invalid_url': "🔗 <b>Неверная ссылка</b>\n\nПроверьте правильность ссылки и попробуйте снова.",
            'server_error': "🔧 <b>Ошибка сервера</b>\n\nВременная проблема на сервере.\nПопробуйте позже.",
            'quota_exceeded': "📊 <b>Превышена квота</b>\n\nДостигнут лимит загрузок.\nПопробуйте позже.",
        }
        
        self.success_templates = {
            'download_completed': "✅ <b>Загрузка завершена!</b>\n\n🎬 <b>Название:</b> {title}\n📺 <b>Платформа:</b> {platform}\n⏱️ <b>Длительность:</b> {duration}\n📊 <b>Размер:</b> {size}",
            'download_started': "⏳ <b>Загрузка начата</b>\n\n🎬 <b>Название:</b> {title}\n📺 <b>Платформа:</b> {platform}\n\nПожалуйста, подождите...",
        }
    
    async def send_error(
        self, 
        message: Message, 
        error_type: str, 
        **kwargs
    ) -> None:
        """Send error notification."""
        try:
            if error_type not in self.error_templates:
                error_type = 'server_error'
            
            error_text = self.error_templates[error_type].format(**kwargs)
            
            # Add help button for certain errors
            keyboard = None
            if error_type in ['unsupported_platform', 'invalid_url']:
                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="📋 Поддерживаемые платформы", callback_data="supported_platforms")],
                    [InlineKeyboardButton(text="❓ Помощь", callback_data="help")]
                ])
            
            await message.answer(error_text, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error sending error notification: {e}")
    
    async def send_success(
        self, 
        message: Message, 
        success_type: str, 
        **kwargs
    ) -> None:
        """Send success notification."""
        try:
            if success_type not in self.success_templates:
                return
            
            success_text = self.success_templates[success_type].format(**kwargs)
            await message.answer(success_text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error sending success notification: {e}")
    
    async def send_info(
        self, 
        message: Message, 
        title: str, 
        content: str,
        buttons: Optional[List[Dict[str, str]]] = None
    ) -> None:
        """Send info notification."""
        try:
            text = f"ℹ️ <b>{title}</b>\n\n{content}"
            
            keyboard = None
            if buttons:
                keyboard_buttons = []
                for button in buttons:
                    keyboard_buttons.append([
                        InlineKeyboardButton(
                            text=button['text'], 
                            callback_data=button['callback_data']
                        )
                    ])
                keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
            
            await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error sending info notification: {e}")
    
    async def send_warning(
        self, 
        message: Message, 
        title: str, 
        content: str,
        action_buttons: Optional[List[Dict[str, str]]] = None
    ) -> None:
        """Send warning notification."""
        try:
            text = f"⚠️ <b>{title}</b>\n\n{content}"
            
            keyboard = None
            if action_buttons:
                keyboard_buttons = []
                for button in action_buttons:
                    keyboard_buttons.append([
                        InlineKeyboardButton(
                            text=button['text'], 
                            callback_data=button['callback_data']
                        )
                    ])
                keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
            
            await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error sending warning notification: {e}")
    
    async def send_maintenance_notice(
        self, 
        message: Message, 
        maintenance_type: str = "scheduled"
    ) -> None:
        """Send maintenance notice."""
        try:
            if maintenance_type == "scheduled":
                text = "🔧 <b>Плановое обслуживание</b>\n\n"
                text += "Сервис временно недоступен из-за планового обслуживания.\n"
                text += "Мы работаем над улучшением сервиса.\n\n"
                text += "⏰ <b>Ожидаемое время восстановления:</b> 30 минут\n"
                text += "📢 <b>Обновления:</b> @SaveVideoBotNews"
            else:
                text = "🔧 <b>Техническое обслуживание</b>\n\n"
                text += "Сервис временно недоступен.\n"
                text += "Мы работаем над решением проблемы.\n\n"
                text += "📢 <b>Обновления:</b> @SaveVideoBotNews"
            
            await message.answer(text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error sending maintenance notice: {e}")
    
    async def send_rate_limit_info(
        self, 
        message: Message, 
        current_usage: int, 
        limit: int, 
        reset_time: int
    ) -> None:
        """Send rate limit information."""
        try:
            text = f"⏱️ <b>Информация о лимитах</b>\n\n"
            text += f"📊 <b>Использовано:</b> {current_usage}/{limit} запросов\n"
            text += f"🔄 <b>Сброс через:</b> {reset_time} секунд\n\n"
            text += f"💡 <b>Совет:</b> Для увеличения лимитов обратитесь к администратору."
            
            await message.answer(text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error sending rate limit info: {e}")
    
    async def send_download_stats(
        self, 
        message: Message, 
        stats: Dict[str, Any]
    ) -> None:
        """Send download statistics."""
        try:
            text = f"📊 <b>Статистика загрузок</b>\n\n"
            text += f"📈 <b>Всего загрузок:</b> {stats.get('total_downloads', 0)}\n"
            text += f"✅ <b>Успешных:</b> {stats.get('successful_downloads', 0)}\n"
            text += f"❌ <b>Неудачных:</b> {stats.get('failed_downloads', 0)}\n"
            text += f"📺 <b>Любимая платформа:</b> {stats.get('favorite_platform', 'N/A')}\n"
            text += f"📅 <b>Последняя загрузка:</b> {stats.get('last_download', 'N/A')}"
            
            await message.answer(text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error sending download stats: {e}")
    
    def format_file_size(self, size_bytes: int) -> str:
        """Format file size in human readable format."""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        
        return f"{size_bytes:.1f} {size_names[i]}"
    
    def format_duration(self, duration_seconds: float) -> str:
        """Format duration in human readable format."""
        if duration_seconds < 60:
            return f"{int(duration_seconds)}с"
        elif duration_seconds < 3600:
            minutes = int(duration_seconds // 60)
            seconds = int(duration_seconds % 60)
            return f"{minutes}м {seconds}с"
        else:
            hours = int(duration_seconds // 3600)
            minutes = int((duration_seconds % 3600) // 60)
            return f"{hours}ч {minutes}м"


# Global notification manager instance
notification_manager = NotificationManager()
