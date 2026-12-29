import asyncio
import logging
from urllib.parse import urlparse

from productspy import (
    BlockedError,
    FetchError,
    ParseError,
    Product,
    UnsupportedSiteError,
    configure,
    get_many,
    get_product_info,
)

import config

logger = logging.getLogger(__name__)

_ALIEXPRESS_HOSTS = ("aliexpress.com", "aliexpress.us")


class AliExpressNotSupportedError(Exception):
    """Raised immediately for AliExpress URLs, before any fetch attempt."""


def configure_scraper() -> None:
    configure(
        min_delay=config.SCRAPER_MIN_DELAY,
        jitter=config.SCRAPER_JITTER,
        max_retries=config.SCRAPER_MAX_RETRIES,
    )


def _reject_if_aliexpress(url: str) -> None:
    host = urlparse(url).netloc.lower()
    if any(host == h or host.endswith("." + h) for h in _ALIEXPRESS_HOSTS):
        raise AliExpressNotSupportedError(
            "روابط AliExpress غير مدعومة حالياً، جرب رابط من Amazon أو Noon أو Carrefour أو Extra أو Jarir."
        )


async def fetch_product(url: str) -> Product:
    _reject_if_aliexpress(url)
    return await asyncio.to_thread(get_product_info, url)


async def fetch_many(urls: list[str]) -> dict[str, Product | Exception]:
    if not urls:
        return {}
    results = await asyncio.to_thread(get_many, urls, raise_on_error=False)
    return dict(zip(urls, results))


__all__ = [
    "AliExpressNotSupportedError",
    "BlockedError",
    "FetchError",
    "ParseError",
    "UnsupportedSiteError",
    "configure_scraper",
    "fetch_product",
    "fetch_many",
]
