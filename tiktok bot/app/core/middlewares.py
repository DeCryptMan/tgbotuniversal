import time
from typing import Any, Awaitable, Callable, Dict, Optional

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject
from redis.asyncio import Redis
from loguru import logger

from app.core.config import settings

class ThrottlingMiddleware(BaseMiddleware):
    """
    Middleware to prevent spamming the bot using Redis.
    """
    def __init__(self, redis: Redis, limit: float = settings.rate_limit):
        self.redis = redis
        self.limit = limit
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or not event.from_user:
            return await handler(event, data)

        user_id = event.from_user.id
        key = f"throttle:{user_id}"
        
        # Check if user is throttled
        last_request = await self.redis.get(key)
        
        if last_request:
            # User is sending messages too fast
            # We can optionally notify the user, but silent drop is often better for bots
            return
            
        # Set throttle key with expiration
        await self.redis.set(key, "1", ex=int(self.limit) if self.limit >= 1 else 1)
        
        return await handler(event, data)

class LoggingMiddleware(BaseMiddleware):
    """
    Middleware for structured logging of all updates.
    """
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        start_time = time.time()
        
        user_id = "unknown"
        if hasattr(event, "from_user") and event.from_user:
            user_id = event.from_user.id
            
        logger.debug(f"Received update from user {user_id}")
        
        result = await handler(event, data)
        
        duration = time.time() - start_time
        logger.debug(f"Update handled in {duration:.3f}s")
        
        return result
