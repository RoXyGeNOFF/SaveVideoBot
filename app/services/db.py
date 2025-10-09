"""
Database service for SaveVideoBot.
Handles PostgreSQL operations and models.
"""

import asyncio
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Text, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Database setup
engine = create_engine(settings.postgres_url, echo=settings.debug)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    """Model for bot users."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    joined_at = Column(DateTime, default=datetime.utcnow, index=True)
    last_activity = Column(DateTime, default=datetime.utcnow)
    is_blocked = Column(Boolean, default=False)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "joined_at": self.joined_at.isoformat() if self.joined_at else None,
            "last_activity": self.last_activity.isoformat() if self.last_activity else None,
            "is_blocked": self.is_blocked,
        }


class DownloadRequest(Base):
    """Model for download requests."""
    __tablename__ = "download_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    link = Column(Text, nullable=False)
    platform = Column(String(100), nullable=True)
    title = Column(Text, nullable=True)
    duration = Column(Float, nullable=True)
    file_size = Column(Integer, nullable=True)
    status = Column(String(50), nullable=False, default="pending")  # pending, processing, completed, failed
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    completed_at = Column(DateTime, nullable=True)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        return {
            "id": str(self.id),
            "user_id": self.user_id,
            "username": self.username,
            "link": self.link,
            "platform": self.platform,
            "title": self.title,
            "duration": self.duration,
            "file_size": self.file_size,
            "status": self.status,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class UserStats(Base):
    """Model for user statistics."""
    __tablename__ = "user_stats"
    
    user_id = Column(Integer, primary_key=True)
    username = Column(String(255), nullable=True)
    total_downloads = Column(Integer, default=0)
    successful_downloads = Column(Integer, default=0)
    failed_downloads = Column(Integer, default=0)
    total_size_downloaded = Column(Integer, default=0)  # in bytes
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        return {
            "user_id": self.user_id,
            "username": self.username,
            "total_downloads": self.total_downloads,
            "successful_downloads": self.successful_downloads,
            "failed_downloads": self.failed_downloads,
            "total_size_downloaded": self.total_size_downloaded,
            "first_seen": self.first_seen.isoformat() if self.first_seen else None,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
        }


class PlatformStats(Base):
    """Model for platform statistics."""
    __tablename__ = "platform_stats"
    
    platform = Column(String(100), primary_key=True)
    total_downloads = Column(Integer, default=0)
    successful_downloads = Column(Integer, default=0)
    failed_downloads = Column(Integer, default=0)
    last_updated = Column(DateTime, default=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        return {
            "platform": self.platform,
            "total_downloads": self.total_downloads,
            "successful_downloads": self.successful_downloads,
            "failed_downloads": self.failed_downloads,
            "last_updated": self.last_updated.isoformat() if self.last_updated else None,
        }


class DatabaseService:
    """Database service for handling all database operations."""
    
    def __init__(self):
        self.engine = engine
        self.SessionLocal = SessionLocal
    
    def get_session(self) -> Session:
        """Get database session."""
        return self.SessionLocal()
    
    async def init_db(self) -> None:
        """Initialize database tables."""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create database tables: {e}")
            raise
    
    async def create_download_request(
        self,
        user_id: int,
        link: str,
        username: Optional[str] = None,
        platform: Optional[str] = None
    ) -> DownloadRequest:
        """Create a new download request."""
        db = self.get_session()
        try:
            request = DownloadRequest(
                user_id=user_id,
                username=username,
                link=link,
                platform=platform,
                status="pending"
            )
            db.add(request)
            db.commit()
            db.refresh(request)
            logger.info(f"Created download request {request.id} for user {user_id}")
            return request
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create download request: {e}")
            raise
        finally:
            db.close()
    
    async def update_download_request(
        self,
        request_id: str,
        **kwargs
    ) -> Optional[DownloadRequest]:
        """Update download request."""
        db = self.get_session()
        try:
            request = db.query(DownloadRequest).filter(DownloadRequest.id == request_id).first()
            if not request:
                return None
            
            for key, value in kwargs.items():
                if hasattr(request, key):
                    setattr(request, key, value)
            
            if kwargs.get("status") == "completed":
                request.completed_at = datetime.utcnow()
            
            db.commit()
            db.refresh(request)
            logger.info(f"Updated download request {request_id}")
            return request
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update download request {request_id}: {e}")
            raise
        finally:
            db.close()
    
    async def get_download_request(self, request_id: str) -> Optional[DownloadRequest]:
        """Get download request by ID."""
        db = self.get_session()
        try:
            return db.query(DownloadRequest).filter(DownloadRequest.id == request_id).first()
        except Exception as e:
            logger.error(f"Failed to get download request {request_id}: {e}")
            return None
        finally:
            db.close()
    
    async def get_user_requests(
        self,
        user_id: int,
        limit: int = 10,
        offset: int = 0
    ) -> List[DownloadRequest]:
        """Get user's download requests."""
        db = self.get_session()
        try:
            return db.query(DownloadRequest)\
                .filter(DownloadRequest.user_id == user_id)\
                .order_by(DownloadRequest.created_at.desc())\
                .offset(offset)\
                .limit(limit)\
                .all()
        except Exception as e:
            logger.error(f"Failed to get user requests for {user_id}: {e}")
            return []
        finally:
            db.close()
    
    async def get_recent_requests(self, limit: int = 50) -> List[DownloadRequest]:
        """Get recent download requests."""
        db = self.get_session()
        try:
            return db.query(DownloadRequest)\
                .order_by(DownloadRequest.created_at.desc())\
                .limit(limit)\
                .all()
        except Exception as e:
            logger.error(f"Failed to get recent requests: {e}")
            return []
        finally:
            db.close()
    
    async def update_user_stats(
        self,
        user_id: int,
        username: Optional[str] = None,
        successful: bool = True,
        file_size: int = 0
    ) -> None:
        """Update user statistics."""
        db = self.get_session()
        try:
            stats = db.query(UserStats).filter(UserStats.user_id == user_id).first()
            if not stats:
                stats = UserStats(
                    user_id=user_id,
                    username=username,
                    first_seen=datetime.utcnow(),
                    last_seen=datetime.utcnow()
                )
                db.add(stats)
            
            stats.total_downloads += 1
            if successful:
                stats.successful_downloads += 1
                stats.total_size_downloaded += file_size
            else:
                stats.failed_downloads += 1
            
            stats.last_seen = datetime.utcnow()
            if username:
                stats.username = username
            
            db.commit()
            logger.debug(f"Updated stats for user {user_id}")
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update user stats for {user_id}: {e}")
        finally:
            db.close()
    
    async def update_platform_stats(
        self,
        platform: str,
        successful: bool = True
    ) -> None:
        """Update platform statistics."""
        db = self.get_session()
        try:
            stats = db.query(PlatformStats).filter(PlatformStats.platform == platform).first()
            if not stats:
                stats = PlatformStats(platform=platform)
                db.add(stats)
            
            stats.total_downloads += 1
            if successful:
                stats.successful_downloads += 1
            else:
                stats.failed_downloads += 1
            
            stats.last_updated = datetime.utcnow()
            db.commit()
            logger.debug(f"Updated stats for platform {platform}")
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update platform stats for {platform}: {e}")
        finally:
            db.close()
    
    async def get_top_platforms(self, limit: int = 10) -> List[PlatformStats]:
        """Get top platforms by download count."""
        db = self.get_session()
        try:
            return db.query(PlatformStats)\
                .order_by(PlatformStats.total_downloads.desc())\
                .limit(limit)\
                .all()
        except Exception as e:
            logger.error(f"Failed to get top platforms: {e}")
            return []
        finally:
            db.close()
    
    async def get_top_users(self, limit: int = 10) -> List[UserStats]:
        """Get top users by download count."""
        db = self.get_session()
        try:
            return db.query(UserStats)\
                .order_by(UserStats.total_downloads.desc())\
                .limit(limit)\
                .all()
        except Exception as e:
            logger.error(f"Failed to get top users: {e}")
            return []
        finally:
            db.close()
    
    async def create_or_update_user(
        self,
        user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> User:
        """Create or update user in database."""
        db = self.get_session()
        try:
            user = db.query(User).filter(User.user_id == user_id).first()
            
            if not user:
                user = User(
                    user_id=user_id,
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    joined_at=datetime.utcnow(),
                    last_activity=datetime.utcnow()
                )
                db.add(user)
                logger.info(f"Created new user {user_id}")
            else:
                # Update existing user info
                user.username = username
                user.first_name = first_name
                user.last_name = last_name
                user.last_activity = datetime.utcnow()
                logger.debug(f"Updated user {user_id}")
            
            db.commit()
            db.refresh(user)
            return user
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create/update user {user_id}: {e}")
            raise
        finally:
            db.close()
    
    async def get_user(self, user_id: int) -> Optional[User]:
        """Get user by user_id."""
        db = self.get_session()
        try:
            return db.query(User).filter(User.user_id == user_id).first()
        except Exception as e:
            logger.error(f"Failed to get user {user_id}: {e}")
            return None
        finally:
            db.close()
    
    async def get_all_users(self, exclude_blocked: bool = True) -> List[User]:
        """Get all users for broadcasting."""
        db = self.get_session()
        try:
            query = db.query(User)
            if exclude_blocked:
                query = query.filter(User.is_blocked == False)
            return query.all()
        except Exception as e:
            logger.error(f"Failed to get all users: {e}")
            return []
        finally:
            db.close()
    
    async def get_user_count(self, exclude_blocked: bool = True) -> int:
        """Get total user count."""
        db = self.get_session()
        try:
            query = db.query(User)
            if exclude_blocked:
                query = query.filter(User.is_blocked == False)
            return query.count()
        except Exception as e:
            logger.error(f"Failed to get user count: {e}")
            return 0
        finally:
            db.close()
    
    async def block_user(self, user_id: int) -> bool:
        """Block user."""
        db = self.get_session()
        try:
            user = db.query(User).filter(User.user_id == user_id).first()
            if user:
                user.is_blocked = True
                db.commit()
                logger.info(f"Blocked user {user_id}")
                return True
            return False
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to block user {user_id}: {e}")
            return False
        finally:
            db.close()
    
    async def unblock_user(self, user_id: int) -> bool:
        """Unblock user."""
        db = self.get_session()
        try:
            user = db.query(User).filter(User.user_id == user_id).first()
            if user:
                user.is_blocked = False
                db.commit()
                logger.info(f"Unblocked user {user_id}")
                return True
            return False
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to unblock user {user_id}: {e}")
            return False
        finally:
            db.close()
    
    async def get_daily_stats(self, days: int = 7) -> List[Dict[str, Any]]:
        """Get daily statistics for the last N days."""
        db = self.get_session()
        try:
            from sqlalchemy import func, cast, Date
            
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)
            
            results = db.query(
                cast(DownloadRequest.created_at, Date).label('date'),
                func.count(DownloadRequest.id).label('total_requests'),
                func.count(func.nullif(DownloadRequest.status == 'completed', False)).label('successful_requests')
            )\
            .filter(DownloadRequest.created_at >= start_date)\
            .group_by(cast(DownloadRequest.created_at, Date))\
            .order_by('date')\
            .all()
            
            return [
                {
                    "date": result.date.isoformat(),
                    "total_requests": result.total_requests,
                    "successful_requests": result.successful_requests
                }
                for result in results
            ]
        except Exception as e:
            logger.error(f"Failed to get daily stats: {e}")
            return []
        finally:
            db.close()


# Global database service instance
db_service = DatabaseService()
