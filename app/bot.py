"""
Telegram bot initialization and configuration for SaveVideoBot.
"""

import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

from app.config import settings
from app.services.limiter import rate_limiter, RateLimitMiddleware
from app.services.db import db_service
from app.utils.logger import setup_logging, get_logger
from app.utils.scheduler import scheduler
from app.handlers import start, downloader, admin, quality_selector, preview

# Setup logging
setup_logging()
logger = get_logger(__name__)

# Initialize bot
bot = Bot(
    token=settings.bot_token,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)

# Initialize dispatcher with Redis storage
storage = RedisStorage.from_url(settings.redis_url)
dp = Dispatcher(storage=storage)

# Add rate limiting middleware
dp.message.middleware(RateLimitMiddleware(rate_limiter))
dp.callback_query.middleware(RateLimitMiddleware(rate_limiter))

# Include routers
dp.include_router(start.router)
dp.include_router(downloader.router)
dp.include_router(admin.router)
dp.include_router(quality_selector.router)
dp.include_router(preview.router)


async def on_startup():
    """Bot startup handler."""
    logger.info("Starting SaveVideoBot...")
    
    try:
        # Initialize services
        await rate_limiter.init_redis()
        await db_service.init_db()
        await scheduler.start()
        
        # Set webhook if in webhook mode
        if settings.bot_mode == "webhook" and settings.webhook_url:
            webhook_url = f"{settings.webhook_url}{settings.webhook_path}"
            await bot.set_webhook(
                url=webhook_url,
                secret_token=settings.webhook_secret
            )
            logger.info(f"Webhook set to: {webhook_url}")
        
        logger.info("SaveVideoBot started successfully!")
    
    except Exception as e:
        logger.error(f"Failed to start SaveVideoBot: {e}")
        raise


async def on_shutdown():
    """Bot shutdown handler."""
    logger.info("Shutting down SaveVideoBot...")
    
    try:
        # Stop scheduler
        await scheduler.stop()
        
        # Delete webhook if in webhook mode
        if settings.bot_mode == "webhook":
            await bot.delete_webhook()
            logger.info("Webhook deleted")
        
        # Close bot session
        await bot.session.close()
        
        logger.info("SaveVideoBot shut down successfully!")
    
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


async def start_polling():
    """Start bot in polling mode."""
    logger.info("Starting bot in polling mode...")
    
    try:
        await on_startup()
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Error in polling mode: {e}")
        raise
    finally:
        await on_shutdown()


def create_webhook_app():
    """Create aiohttp application for webhook mode."""
    app = web.Application()
    
    # Create webhook handler
    webhook_handler = SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=settings.webhook_secret
    )
    
    # Register webhook endpoint
    webhook_handler.register(app, path=settings.webhook_path)
    
    # Setup application
    setup_application(app, dp, bot=bot)
    
    return app


async def start_webhook():
    """Start bot in webhook mode."""
    logger.info("Starting bot in webhook mode...")
    
    try:
        await on_startup()
        
        # Create webhook app
        app = create_webhook_app()
        
        # Start web server
        runner = web.AppRunner(app)
        await runner.setup()
        
        site = web.TCPSite(runner, settings.host, settings.port)
        await site.start()
        
        logger.info(f"Webhook server started on {settings.host}:{settings.port}")
        
        # Keep running
        try:
            await asyncio.Future()  # Run forever
        except KeyboardInterrupt:
            logger.info("Received shutdown signal")
        finally:
            await runner.cleanup()
            await on_shutdown()
    
    except Exception as e:
        logger.error(f"Error in webhook mode: {e}")
        raise


def main():
    """Main entry point."""
    if settings.bot_mode == "webhook":
        asyncio.run(start_webhook())
    else:
        asyncio.run(start_polling())


if __name__ == "__main__":
    main()
