import logging

import asyncpg
from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import scraper
from db.queries import products as products_queries
from db.queries import tracking as tracking_queries

logger = logging.getLogger(__name__)

CONDITION_MESSAGES = {
    "any_change": "🔔 تغيّر سعر منتجك",
    "price_dropped": "📉 انخفض سعر منتجك",
    "target_reached": "🎯 وصل منتجك للسعر المستهدف",
    "stock_change": "📦 تغيّرت حالة توفر منتجك",
}


def _evaluate_tracking(tracking: asyncpg.Record, old_price, new_price, old_stock, new_stock):
    condition_type = tracking["condition_type"]

    if condition_type == "any_change":
        if new_price is not None and old_price != new_price:
            return str(old_price), str(new_price)

    elif condition_type == "price_dropped":
        if old_price is not None and new_price is not None and new_price < old_price:
            return str(old_price), str(new_price)

    elif condition_type == "target_reached":
        target_price = tracking["target_price"]
        if new_price is not None and target_price is not None and new_price <= target_price:
            return str(new_price), str(target_price)

    elif condition_type == "stock_change":
        if new_stock is not None and old_stock != new_stock:
            return str(old_stock), str(new_stock)

    return None


def _format_alert_body(condition_type: str, old_value: str, new_value: str) -> str:
    if condition_type == "stock_change":
        old_label = "متوفر ✅" if old_value == "True" else "غير متوفر ❌"
        new_label = "متوفر ✅" if new_value == "True" else "غير متوفر ❌"
        return f"📍 كان: {old_label}\n📍 صار: {new_label}"

    if condition_type == "target_reached":
        return f"💰 السعر الحالي: {old_value}\n🎯 السعر المستهدف: {new_value}"

    return f"💰 كان: {old_value}\n💰 صار: {new_value}"


async def _send_alert(
    bot: Bot,
    telegram_id: int,
    product: asyncpg.Record,
    condition_type: str,
    old_value: str,
    new_value: str,
) -> None:
    header = CONDITION_MESSAGES[condition_type]
    body = _format_alert_body(condition_type, old_value, new_value)
    text = f"{header}\n📦 {product['product_name'] or product['url']}\n{body}\n🔗 {product['url']}"
    try:
        await bot.send_message(telegram_id, text)
    except Exception:
        logger.exception("Failed to send alert to telegram_id=%s", telegram_id)


async def check_prices(bot: Bot, pool: asyncpg.Pool) -> None:
    products = await products_queries.get_active_tracked_products(pool)
    if not products:
        return

    url_to_product = {p["url"]: p for p in products}
    results = await scraper.fetch_many(list(url_to_product.keys()))

    for url, result in results.items():
        product = url_to_product[url]

        if isinstance(result, scraper.UnsupportedSiteError):
            logger.error("Unexpected UnsupportedSiteError for an already stored product: %s", url)
            continue
        if isinstance(result, (scraper.BlockedError, scraper.FetchError)):
            logger.warning("Temporary failure fetching %s: %s - will retry on the next cycle", url, result)
            continue
        if isinstance(result, scraper.ParseError):
            logger.error("Page layout changed for this product, the site tracker needs review: %s - %s", url, result)
            continue
        if isinstance(result, Exception):
            logger.exception("Unexpected error fetching %s", url, exc_info=result)
            continue

        product_info = result
        old_price = product["current_price"]
        old_stock = product["in_stock"]
        new_price = product_info.price
        new_stock = product_info.in_stock

        await products_queries.update_price_info(
            pool,
            product["id"],
            new_price,
            old_price,
            product_info.list_price,
            new_stock,
        )

        trackings = await tracking_queries.get_active_trackings_for_product(pool, product["id"])
        for t in trackings:
            evaluation = _evaluate_tracking(t, old_price, new_price, old_stock, new_stock)
            if evaluation is None:
                continue

            old_value, new_value = evaluation
            await _send_alert(bot, t["telegram_id"], product, t["condition_type"], old_value, new_value)
            await tracking_queries.log_alert(pool, t["id"], old_value, new_value)

            if t["condition_type"] == "target_reached":
                await tracking_queries.deactivate_tracking(pool, t["id"])


def create_scheduler(bot: Bot, pool: asyncpg.Pool, interval_minutes: int) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        check_prices,
        "interval",
        minutes=interval_minutes,
        args=[bot, pool],
        id="check_prices",
        max_instances=1,
    )
    return scheduler
