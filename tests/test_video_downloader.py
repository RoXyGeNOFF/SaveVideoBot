"""Tests for video downloader service."""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from app.services.video_downloader import VideoDownloader


class TestVideoDownloader:
    """Test cases for VideoDownloader class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.downloader = VideoDownloader()
    
    def test_detect_platform_youtube(self):
        """Test YouTube platform detection."""
        urls = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ",
            "https://m.youtube.com/watch?v=dQw4w9WgXcQ"
        ]
        
        for url in urls:
            platform = self.downloader.detect_platform(url)
            assert platform == "YouTube"
    
    def test_detect_platform_tiktok(self):
        """Test TikTok platform detection."""
        urls = [
            "https://www.tiktok.com/@user/video/1234567890",
            "https://vm.tiktok.com/ABC123/",
            "https://tiktok.com/@user/video/1234567890"
        ]
        
        for url in urls:
            platform = self.downloader.detect_platform(url)
            assert platform == "TikTok"
    
    def test_detect_platform_instagram(self):
        """Test Instagram platform detection."""
        urls = [
            "https://www.instagram.com/p/ABC123/",
            "https://instagram.com/p/ABC123/",
            "https://www.instagram.com/reel/ABC123/"
        ]
        
        for url in urls:
            platform = self.downloader.detect_platform(url)
            assert platform == "Instagram"
    
    def test_detect_platform_unsupported(self):
        """Test unsupported platform detection."""
        urls = [
            "https://example.com/video",
            "https://unknown-platform.com/video",
            "not-a-url"
        ]
        
        for url in urls:
            platform = self.downloader.detect_platform(url)
            assert platform is None
    
    def test_is_supported_url(self):
        """Test URL support checking."""
        supported_urls = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://www.tiktok.com/@user/video/1234567890",
            "https://www.instagram.com/p/ABC123/"
        ]
        
        unsupported_urls = [
            "https://example.com/video",
            "not-a-url",
            "ftp://example.com/video"
        ]
        
        for url in supported_urls:
            assert self.downloader.is_supported_url(url) is True
        
        for url in unsupported_urls:
            assert self.downloader.is_supported_url(url) is False
    
    def test_get_url_hash(self):
        """Test URL hashing."""
        url1 = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        url2 = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        url3 = "https://www.youtube.com/watch?v=different"
        
        hash1 = self.downloader.get_url_hash(url1)
        hash2 = self.downloader.get_url_hash(url2)
        hash3 = self.downloader.get_url_hash(url3)
        
        assert hash1 == hash2  # Same URL should produce same hash
        assert hash1 != hash3  # Different URLs should produce different hashes
        assert len(hash1) == 32  # MD5 hash length
    
    def test_validate_url(self):
        """Test URL validation."""
        valid_urls = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "http://example.com/video",
            "https://subdomain.example.com/path"
        ]
        
        invalid_urls = [
            "not-a-url",
            "ftp://example.com/video",
            "javascript:alert('xss')",
            "mailto:test@example.com"
        ]
        
        for url in valid_urls:
            is_valid, _ = self.downloader.validate_url(url)
            assert is_valid is True
        
        for url in invalid_urls:
            is_valid, _ = self.downloader.validate_url(url)
            assert is_valid is False
    
    @pytest.mark.asyncio
    async def test_get_video_info_success(self):
        """Test successful video info retrieval."""
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        
        mock_info = {
            "id": "dQw4w9WgXcQ",
            "title": "Test Video",
            "duration": 180,
            "uploader": "Test User",
            "view_count": 1000000,
            "thumbnail": "https://example.com/thumb.jpg"
        }
        
        with patch('yt_dlp.YoutubeDL') as mock_ydl:
            mock_ydl_instance = Mock()
            mock_ydl_instance.extract_info.return_value = mock_info
            mock_ydl.return_value.__enter__.return_value = mock_ydl_instance
            
            result = await self.downloader.get_video_info(url)
            
            assert result is not None
            assert result["title"] == "Test Video"
            assert result["duration"] == 180
            assert result["uploader"] == "Test User"
    
    @pytest.mark.asyncio
    async def test_get_video_info_failure(self):
        """Test video info retrieval failure."""
        url = "https://invalid-url.com/video"
        
        with patch('yt_dlp.YoutubeDL') as mock_ydl:
            mock_ydl_instance = Mock()
            mock_ydl_instance.extract_info.side_effect = Exception("Download error")
            mock_ydl.return_value.__enter__.return_value = mock_ydl_instance
            
            result = await self.downloader.get_video_info(url)
            
            assert result is None
    
    @pytest.mark.asyncio
    async def test_download_video_success(self):
        """Test successful video download."""
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        user_id = 123456789
        
        mock_download_result = {
            "file_path": "/tmp/test_video.mp4",
            "file_size": 1024000,
            "filename": "test_video.mp4",
            "format_type": "video"
        }
        
        with patch.object(self.downloader, 'get_video_info', return_value={"title": "Test Video"}):
            with patch.object(self.downloader, '_download_with_ydl', return_value=True):
                with patch.object(self.downloader, '_find_downloaded_file') as mock_find:
                    mock_file = Mock()
                    mock_file.stat.return_value.st_size = 1024000
                    mock_file.name = "test_video.mp4"
                    mock_find.return_value = mock_file
                    
                    result = await self.downloader.download_video(url, user_id)
                    
                    assert result is not None
                    assert result["file_size"] == 1024000
                    assert result["filename"] == "test_video.mp4"
    
    @pytest.mark.asyncio
    async def test_download_video_failure(self):
        """Test video download failure."""
        url = "https://invalid-url.com/video"
        user_id = 123456789
        
        with patch.object(self.downloader, 'get_video_info', return_value=None):
            result = await self.downloader.download_video(url, user_id)
            
            assert result is None
    
    def test_get_supported_platforms(self):
        """Test getting supported platforms."""
        platforms = self.downloader.get_supported_platforms()
        
        assert isinstance(platforms, dict)
        assert "YouTube" in platforms.values()
        assert "TikTok" in platforms.values()
        assert "Instagram" in platforms.values()
        assert "youtube.com" in platforms.keys()
        assert "tiktok.com" in platforms.keys()
