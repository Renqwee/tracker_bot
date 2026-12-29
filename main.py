import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand, BotCommandScopeChat, BotCommandScopeDefault

import config
import scraper
from bot.handlers import add_product, admin, broadcast, contact, delete_product, my_products, start
from bot.middlewares import DbPoolMiddleware
from db.pool import close_pool, init_pool
from scheduler import create_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

PUBLIC_COMMANDS = [
    BotCommand(command="start", description="بدء استخدام البوت"),
    BotCommand(command="add", description="إضافة منتج للتتبع"),
    BotCommand(command="products", description="عرض منتجاتك المتتبعة"),
    BotCommand(command="contact", description="تواصل معنا"),
    BotCommand(command="help", description="عرض المساعدة"),
]

ADMIN_COMMANDS = PUBLIC_COMMANDS + [
    BotCommand(command="admin", description="لوحة إحصائيات الأدمن"),
    BotCommand(command="broadcast", description="إرسال رسالة لجميع المستخدمين"),
    BotCommand(command="chatid", description="عرض chat_id الحالي"),
]


async def _setup_bot_commands(bot: Bot) -> None:
    await bot.set_my_commands(PUBLIC_COMMANDS, scope=BotCommandScopeDefault())
    for admin_id in config.ADMIN_IDS:
        try:
            await bot.set_my_commands(ADMIN_COMMANDS, scope=BotCommandScopeChat(chat_id=admin_id))
        except Exception:
            logger.warning(
                "Could not set the admin command menu for %s (they must have started a chat with the bot first)",
                admin_id,
            )


async def main() -> None:
    pool = await init_pool()
    scraper.configure_scraper()

    bot = Bot(token=config.BOT_TOKEN)
    dp = Dispatcher()

    dp.update.middleware(DbPoolMiddleware(pool))

    dp.include_router(start.router)
    dp.include_router(add_product.router)
    dp.include_router(my_products.router)
    dp.include_router(delete_product.router)
    dp.include_router(contact.router)
    dp.include_router(admin.router)
    dp.include_router(broadcast.router)

    await _setup_bot_commands(bot)

    apscheduler = create_scheduler(bot, pool, config.CHECK_INTERVAL_MINUTES)
    apscheduler.start()

    try:
        logger.info("Bot is running...")
        await dp.start_polling(bot)
    finally:
        apscheduler.shutdown(wait=False)
        await bot.session.close()
        await close_pool()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped.")
