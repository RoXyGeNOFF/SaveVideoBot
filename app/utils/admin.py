"""
Admin utilities for SaveVideoBot.
"""

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


def is_admin(user_id: int) -> bool:
    """
    Check if user is admin.
    
    Args:
        user_id: Telegram user ID
        
    Returns:
        True if user is admin, False otherwise
    """
    return user_id in settings.admin_ids


def get_admin_ids() -> list[int]:
    """
    Get list of admin IDs.
    
    Returns:
        List of admin user IDs
    """
    return settings.admin_ids.copy()


def add_admin(user_id: int) -> bool:
    """
    Add user to admin list (runtime only, not persistent).
    
    Args:
        user_id: Telegram user ID to add
        
    Returns:
        True if added, False if already admin
    """
    if user_id not in settings.admin_ids:
        settings.admin_ids.append(user_id)
        logger.info(f"Added admin {user_id}")
        return True
    return False


def remove_admin(user_id: int) -> bool:
    """
    Remove user from admin list (runtime only, not persistent).
    
    Args:
        user_id: Telegram user ID to remove
        
    Returns:
        True if removed, False if not admin
    """
    if user_id in settings.admin_ids:
        settings.admin_ids.remove(user_id)
        logger.info(f"Removed admin {user_id}")
        return True
    return False
