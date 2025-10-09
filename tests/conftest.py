"""Pytest configuration and fixtures for SaveVideoBot tests."""

import pytest
import asyncio
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.services.db import Base, db_service
from app.config import settings


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine."""
    # Use in-memory SQLite for testing
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    await engine.dispose()


@pytest.fixture
async def test_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create test database session."""
    async_session = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def test_db_service(test_session):
    """Create test database service."""
    # Mock the database service to use test session
    original_get_session = db_service.get_session
    db_service.get_session = lambda: test_session
    
    yield db_service
    
    # Restore original method
    db_service.get_session = original_get_session


@pytest.fixture
def sample_user_data():
    """Sample user data for testing."""
    return {
        "user_id": 123456789,
        "username": "testuser",
        "first_name": "Test",
        "last_name": "User"
    }


@pytest.fixture
def sample_video_urls():
    """Sample video URLs for testing."""
    return {
        "youtube": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "tiktok": "https://www.tiktok.com/@user/video/1234567890",
        "instagram": "https://www.instagram.com/p/ABC123/",
        "twitter": "https://twitter.com/user/status/1234567890",
        "unsupported": "https://example.com/video"
    }


@pytest.fixture
def mock_telegram_user():
    """Mock Telegram user object."""
    from unittest.mock import Mock
    
    user = Mock()
    user.id = 123456789
    user.username = "testuser"
    user.first_name = "Test"
    user.last_name = "User"
    user.full_name = "Test User"
    
    return user


@pytest.fixture
def mock_telegram_message(mock_telegram_user):
    """Mock Telegram message object."""
    from unittest.mock import Mock
    
    message = Mock()
    message.from_user = mock_telegram_user
    message.chat.id = 123456789
    message.message_id = 1
    message.text = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    message.answer = Mock()
    message.edit_text = Mock()
    
    return message


@pytest.fixture
def mock_telegram_callback_query(mock_telegram_user):
    """Mock Telegram callback query object."""
    from unittest.mock import Mock
    
    callback_query = Mock()
    callback_query.from_user = mock_telegram_user
    callback_query.data = "test_callback_data"
    callback_query.message = Mock()
    callback_query.message.edit_text = Mock()
    callback_query.answer = Mock()
    
    return callback_query
