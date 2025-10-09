"""Tests for admin functions."""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from app.utils.admin import is_admin, get_admin_ids, add_admin, remove_admin
from app.services.db import db_service
from app.handlers.admin import broadcast_states


class TestAdminUtils:
    """Test cases for admin utilities."""
    
    def test_is_admin_single_id(self):
        """Test admin check with single ID."""
        with patch('app.config.settings') as mock_settings:
            mock_settings.admin_ids = [123456789]
            
            assert is_admin(123456789) is True
            assert is_admin(987654321) is False
    
    def test_is_admin_multiple_ids(self):
        """Test admin check with multiple IDs."""
        with patch('app.config.settings') as mock_settings:
            mock_settings.admin_ids = [123456789, 987654321]
            
            assert is_admin(123456789) is True
            assert is_admin(987654321) is True
            assert is_admin(555555555) is False
    
    def test_get_admin_ids(self):
        """Test getting admin IDs."""
        with patch('app.config.settings') as mock_settings:
            mock_settings.admin_ids = [123456789, 987654321]
            
            admin_ids = get_admin_ids()
            assert admin_ids == [123456789, 987654321]
            assert admin_ids is not mock_settings.admin_ids  # Should be a copy
    
    def test_add_admin(self):
        """Test adding admin."""
        with patch('app.config.settings') as mock_settings:
            mock_settings.admin_ids = [123456789]
            
            result = add_admin(987654321)
            assert result is True
            assert 987654321 in mock_settings.admin_ids
            
            # Adding existing admin should return False
            result = add_admin(123456789)
            assert result is False
    
    def test_remove_admin(self):
        """Test removing admin."""
        with patch('app.config.settings') as mock_settings:
            mock_settings.admin_ids = [123456789, 987654321]
            
            result = remove_admin(123456789)
            assert result is True
            assert 123456789 not in mock_settings.admin_ids
            
            # Removing non-existing admin should return False
            result = remove_admin(555555555)
            assert result is False


class TestUserManagement:
    """Test cases for user management functions."""
    
    @pytest.mark.asyncio
    async def test_create_or_update_user_new(self, test_db_service):
        """Test creating new user."""
        user = await db_service.create_or_update_user(
            user_id=123456789,
            username="testuser",
            first_name="Test",
            last_name="User"
        )
        
        assert user.user_id == 123456789
        assert user.username == "testuser"
        assert user.first_name == "Test"
        assert user.last_name == "User"
        assert user.is_blocked is False
    
    @pytest.mark.asyncio
    async def test_create_or_update_user_existing(self, test_db_service):
        """Test updating existing user."""
        # Create user first
        await db_service.create_or_update_user(
            user_id=123456789,
            username="olduser",
            first_name="Old",
            last_name="Name"
        )
        
        # Update user
        user = await db_service.create_or_update_user(
            user_id=123456789,
            username="newuser",
            first_name="New",
            last_name="Name"
        )
        
        assert user.user_id == 123456789
        assert user.username == "newuser"
        assert user.first_name == "New"
        assert user.last_name == "Name"
    
    @pytest.mark.asyncio
    async def test_get_user(self, test_db_service):
        """Test getting user by ID."""
        # Create user
        await db_service.create_or_update_user(
            user_id=123456789,
            username="testuser"
        )
        
        # Get user
        user = await db_service.get_user(123456789)
        assert user is not None
        assert user.user_id == 123456789
        assert user.username == "testuser"
        
        # Get non-existing user
        user = await db_service.get_user(999999999)
        assert user is None
    
    @pytest.mark.asyncio
    async def test_get_all_users(self, test_db_service):
        """Test getting all users."""
        # Create multiple users
        await db_service.create_or_update_user(user_id=111111111, username="user1")
        await db_service.create_or_update_user(user_id=222222222, username="user2")
        await db_service.create_or_update_user(user_id=333333333, username="user3")
        
        # Block one user
        await db_service.block_user(222222222)
        
        # Get all users (excluding blocked)
        users = await db_service.get_all_users(exclude_blocked=True)
        assert len(users) == 2
        
        # Get all users (including blocked)
        users = await db_service.get_all_users(exclude_blocked=False)
        assert len(users) == 3
    
    @pytest.mark.asyncio
    async def test_block_unblock_user(self, test_db_service):
        """Test blocking and unblocking user."""
        # Create user
        await db_service.create_or_update_user(user_id=123456789, username="testuser")
        
        # Block user
        result = await db_service.block_user(123456789)
        assert result is True
        
        user = await db_service.get_user(123456789)
        assert user.is_blocked is True
        
        # Unblock user
        result = await db_service.unblock_user(123456789)
        assert result is True
        
        user = await db_service.get_user(123456789)
        assert user.is_blocked is False
        
        # Try to block non-existing user
        result = await db_service.block_user(999999999)
        assert result is False


class TestBroadcastFunctionality:
    """Test cases for broadcast functionality."""
    
    def test_broadcast_state_management(self):
        """Test broadcast state management."""
        admin_id = 123456789
        
        # Initially no broadcast state
        assert admin_id not in broadcast_states
        
        # Set broadcast state
        broadcast_states[admin_id] = {
            "waiting_for_content": True,
            "content_type": None,
            "text": None,
            "photo": None
        }
        
        assert admin_id in broadcast_states
        assert broadcast_states[admin_id]["waiting_for_content"] is True
        
        # Clear broadcast state
        del broadcast_states[admin_id]
        assert admin_id not in broadcast_states
    
    @pytest.mark.asyncio
    async def test_broadcast_content_handling(self, mock_telegram_message):
        """Test broadcast content handling."""
        from app.handlers.admin import handle_broadcast_content
        
        admin_id = 123456789
        mock_telegram_message.from_user.id = admin_id
        
        # Set broadcast state
        broadcast_states[admin_id] = {
            "waiting_for_content": True,
            "content_type": None,
            "text": None,
            "photo": None
        }
        
        # Test text content
        mock_telegram_message.text = "Test broadcast message"
        mock_telegram_message.photo = None
        
        with patch('app.handlers.admin.start_broadcast') as mock_start:
            await handle_broadcast_content(mock_telegram_message)
            
            assert broadcast_states[admin_id]["content_type"] == "text"
            assert broadcast_states[admin_id]["text"] == "Test broadcast message"
            assert broadcast_states[admin_id]["waiting_for_content"] is False
            mock_start.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_broadcast_cancel(self, mock_telegram_message):
        """Test broadcast cancellation."""
        from app.handlers.admin import cancel_broadcast
        
        admin_id = 123456789
        mock_telegram_message.from_user.id = admin_id
        
        # Set broadcast state
        broadcast_states[admin_id] = {
            "waiting_for_content": True,
            "content_type": None,
            "text": None,
            "photo": None
        }
        
        mock_telegram_message.text = "/cancel"
        mock_telegram_message.answer = AsyncMock()
        
        await cancel_broadcast(mock_telegram_message)
        
        assert admin_id not in broadcast_states
        mock_telegram_message.answer.assert_called_with("❌ Рассылка отменена.")


class TestAdminCommands:
    """Test cases for admin commands."""
    
    @pytest.mark.asyncio
    async def test_admin_command_access(self, mock_telegram_message):
        """Test admin command access control."""
        from app.handlers.admin import admin_command
        
        # Test admin access
        mock_telegram_message.from_user.id = 123456789  # Admin ID
        
        with patch('app.config.settings') as mock_settings:
            mock_settings.admin_ids = [123456789]
            
            mock_telegram_message.answer = AsyncMock()
            await admin_command(mock_telegram_message)
            mock_telegram_message.answer.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_admin_command_no_access(self, mock_telegram_message):
        """Test admin command access denied."""
        from app.handlers.admin import admin_command
        
        # Test non-admin access
        mock_telegram_message.from_user.id = 999999999  # Non-admin ID
        
        with patch('app.config.settings') as mock_settings:
            mock_settings.admin_ids = [123456789]
            
            mock_telegram_message.answer = AsyncMock()
            await admin_command(mock_telegram_message)
            mock_telegram_message.answer.assert_called_with("❌ У вас нет прав администратора.")
