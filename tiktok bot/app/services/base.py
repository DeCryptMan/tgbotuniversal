from abc import ABC, abstractmethod
from typing import Optional, Dict, Any

class BaseDownloader(ABC):
    """
    Abstract base class for all platform downloaders.
    Follows the Strategy Pattern for multi-platform support.
    """
    @abstractmethod
    async def fetch_info(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Fetches media information from the platform.
        """
        pass

    @abstractmethod
    def extract_media(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Standardizes the output format for the bot.
        Expected output keys: type (video/slideshow/photo), video_url, images, music_url, etc.
        """
        pass
