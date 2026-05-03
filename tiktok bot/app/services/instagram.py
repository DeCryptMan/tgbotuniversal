import asyncio
import yt_dlp
from loguru import logger
from typing import Optional, Dict, Any
from concurrent.futures import ThreadPoolExecutor

from app.services.base import BaseDownloader
from app.core.telemetry import DOWNLOADS_TOTAL, ERRORS_TOTAL, PROCESSING_TIME

class InstagramService(BaseDownloader):
    """
    Instagram Reels downloader using yt-dlp for direct extraction.
    """
    def __init__(self, redis: Optional[Any] = None):
        self.redis = redis
        # yt-dlp options for direct extraction without downloading the file
        self.ydl_opts = {
            'format': 'bestvideo+bestaudio/best',
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            'skip_download': True,
            # Instagram specific options
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            }
        }

    async def _extract_info_async(self, url: str) -> Dict[str, Any]:
        """
        Runs yt-dlp extraction in a thread pool to avoid blocking the event loop.
        """
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                return await loop.run_in_executor(
                    executor, 
                    lambda: ydl.extract_info(url, download=False)
                )

    async def fetch_info(self, url: str) -> Optional[Dict[str, Any]]:
        with PROCESSING_TIME.time():
            try:
                # yt-dlp is powerful enough that we might not need caching for info
                # as the URLs expire quickly anyway.
                info = await self._extract_info_async(url)
                
                if info:
                    DOWNLOADS_TOTAL.labels(service="instagram").inc()
                    return info
                
                return None

            except Exception as e:
                logger.exception(f"yt-dlp Instagram extraction error: {e}")
                ERRORS_TOTAL.labels(type="instagram_ytdlp_error").inc()
                return None

    def extract_media(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extracts media from yt-dlp response.
        """
        # Get the direct video URL
        video_url = data.get('url')
        if not video_url:
            # Sometimes it's in formats
            formats = data.get('formats', [])
            if formats:
                # Filter for best mp4 video
                video_url = formats[-1].get('url')

        return {
            "type": "video",
            "video_url": video_url,
            "images": [],
            "music_url": None,
            "title": data.get('title', 'Instagram Media'),
            "author": data.get('uploader', 'Instagram User'),
            "views": data.get('view_count', 0),
            "likes": data.get('like_count', 0)
        }
