import asyncio
import sys
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from redis.asyncio import Redis
from loguru import logger

from app.core.config import settings
from app.core.logger import setup_logger
from app.core.middlewares import ThrottlingMiddleware, LoggingMiddleware
from app.core.telemetry import start_telemetry_server
from app.handlers import commands, downloader

async def on_startup(bot: Bot):
    logger.info("Silent Node booting...")
    asyncio.create_task(start_telemetry_server(
        host=settings.telemetry_host, 
        port=settings.telemetry_port
    ))
    
async def on_shutdown(dispatcher: Dispatcher, bot: Bot):
    logger.info("Silent Node shutting down...")
    await bot.session.close()

async def main() -> None:
    setup_logger()
    logger.info("--- [SILENT STEALTH MODE ACTIVE] ---")
    
    try:
        redis = Redis.from_url(settings.redis_url, decode_responses=True)
        await redis.ping()
        logger.info("Redis link: ACTIVE")
    except Exception as e:
        logger.error(f"Redis link: INACTIVE ({e})")
        redis = None

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    dp = Dispatcher()

    dp.update.outer_middleware(LoggingMiddleware())
    if redis:
        dp.message.outer_middleware(ThrottlingMiddleware(redis=redis))

    dp.include_router(commands.router)
    dp.include_router(downloader.router)

    if redis:
        dp["redis"] = redis

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    try:
        logger.info("Polling in Stealth Mode...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.critical(f"NODE CRASH: {e}")
        sys.exit(1)
    finally:
        if redis:
            await redis.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Node offline")
