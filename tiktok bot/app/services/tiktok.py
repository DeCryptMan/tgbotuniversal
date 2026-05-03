import httpx
import ujson
import random
from loguru import logger
from typing import Optional, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from redis.asyncio import Redis

from app.core.config import settings
from app.core.telemetry import DOWNLOADS_TOTAL, ERRORS_TOTAL, PROCESSING_TIME
from app.services.base import BaseDownloader

class TikTokService(BaseDownloader):
    def __init__(self, redis: Optional[Redis] = None):
        self.api_url = settings.tikwm_api_url
        self.redis = redis
        self.proxies = settings.proxies

    def _get_random_proxy(self) -> Optional[str]:
        if not self.proxies:
            return None
        return random.choice(self.proxies)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.RequestError)),
        reraise=True
    )
    async def _make_request(self, url: str) -> Dict[str, Any]:
        proxy = self._get_random_proxy()
        async with httpx.AsyncClient(timeout=20.0, http2=True, proxy=proxy) as client:
            response = await client.post(
                self.api_url,
                data={"url": url, "hd": 1}
            )
            response.raise_for_status()
            return response.json()

    async def fetch_info(self, url: str) -> Optional[Dict[str, Any]]:
        with PROCESSING_TIME.time():
            cache_key = f"tiktok:info:{url}"
            if self.redis:
                cached = await self.redis.get(cache_key)
                if cached: return ujson.loads(cached)

            try:
                data = await self._make_request(url)
                if data.get("code") == 0:
                    res = data.get("data")
                    if self.redis and res:
                        await self.redis.set(cache_key, ujson.dumps(res), ex=3600)
                    DOWNLOADS_TOTAL.labels(service="tiktok").inc()
                    return res
                ERRORS_TOTAL.labels(type="tiktok_api_error").inc()
                return None
            except Exception as e:
                logger.exception(f"TikTok fetch error: {e}")
                ERRORS_TOTAL.labels(type="tiktok_exception").inc()
                return None

    def extract_media(self, data: Dict[str, Any]) -> Dict[str, Any]:
        stats = data.get("stats", {})
        return {
            "type": "slideshow" if data.get("images") else "video",
            "video_url": data.get("hdplay") or data.get("play"),
            "music_url": data.get("music"),
            "images": data.get("images", []),
            "title": data.get("title", ""),
            "author": data.get("author", {}).get("nickname", "Unknown"),
            "views": stats.get("playCount", 0),
            "likes": stats.get("diggCount", 0)
        }
