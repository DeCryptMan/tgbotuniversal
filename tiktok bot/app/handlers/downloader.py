import re
from aiogram import Router, types, F, Bot
from aiogram.enums import ChatAction
from aiogram.types import InputMediaPhoto
from redis.asyncio import Redis
from loguru import logger

from app.services.tiktok import TikTokService
from app.services.instagram import InstagramService

router = Router()

# Regex patterns
TIKTOK_RE = re.compile(r'(https?://(?:www\.|vm\.|vt\.)?tiktok\.com/\S+)')
INSTAGRAM_RE = re.compile(r'(https?://(?:www\.)?instagram\.com/(?:p|reels|reel|tv)/\S+)')

@router.message(F.text.regexp(TIKTOK_RE) | F.text.regexp(INSTAGRAM_RE))
async def universal_download_handler(message: types.Message, bot: Bot, redis: Redis):
    """
    Universal Stealth Downloader: Detects platform and delivers media silently.
    """
    text = message.text
    tiktok_match = TIKTOK_RE.search(text)
    insta_match = INSTAGRAM_RE.search(text)

    # Select Service
    if tiktok_match:
        url = tiktok_match.group(1)
        service = TikTokService(redis=redis)
        logger.info(f"Processing TikTok: {url}")
    elif insta_match:
        url = insta_match.group(1)
        service = InstagramService(redis=redis)
        logger.info(f"Processing Instagram: {url}")
    else:
        return

    # Silent feedback
    await bot.send_chat_action(chat_id=message.chat.id, action=ChatAction.UPLOAD_VIDEO)
    
    try:
        info = await service.fetch_info(url)
        if not info: return

        media = service.extract_media(info)

        if media["type"] == "slideshow" and media["images"]:
            album = [InputMediaPhoto(media=img) for img in media["images"][:10]]
            await message.reply_media_group(media=album)
        elif media["video_url"]:
            video_url = media["video_url"]
            if video_url.startswith("//"): video_url = "https:" + video_url
            
            await message.reply_video(
                video=types.URLInputFile(video_url),
                supports_streaming=True
            )

    except Exception as e:
        logger.exception(f"Universal handler error: {e}")
