import logging
from decimal import Decimal, InvalidOperation

import asyncpg
from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import scraper
from bot.keyboards import CONDITION_LABELS, cancel_keyboard, condition_type_keyboard
from bot.states import AddProduct
from db.queries import products as products_queries
from db.queries import tracking as tracking_queries
from db.queries import users as users_queries

logger = logging.getLogger(__name__)

router = Router(name="add_product")


@router.message(Command("add"))
async def cmd_add(message: Message, state: FSMContext) -> None:
    await state.set_state(AddProduct.waiting_url)
    await message.answer(
        "أرسل رابط المنتج اللي تبي تتابع سعره:",
        reply_markup=cancel_keyboard(),
    )


@router.callback_query(F.data == "cancel")
async def cb_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("تم الإلغاء ❌")
    await callback.answer()


@router.message(StateFilter(AddProduct.waiting_url))
async def process_url(message: Message, state: FSMContext, pool: asyncpg.Pool) -> None:
    url = (message.text or "").strip()
    if not url.startswith("http"):
        await message.answer("هذا مو رابط صحيح، أرسل رابط المنتج كامل.", reply_markup=cancel_keyboard())
        return

    status_message = await message.answer("⏳ جاري جلب بيانات المنتج...")

    try:
        product = await scraper.fetch_product(url)
    except scraper.AliExpressNotSupportedError as e:
        await status_message.edit_text(str(e))
        return
    except scraper.UnsupportedSiteError:
        await status_message.edit_text(
            "هذا الموقع غير مدعوم حالياً 🙁\n"
            "المواقع المدعومة: Amazon، Noon، Carrefour KSA، Extra، Jarir، Nahdi، Lulu."
        )
        return
    except (scraper.BlockedError, scraper.FetchError):
        await status_message.edit_text(
            "صار خطأ مؤقت بجلب بيانات المنتج، جرب ترسل الرابط مرة ثانية بعد شوي.",
            reply_markup=cancel_keyboard(),
        )
        return
    except scraper.ParseError:
        logger.error("ParseError while fetching product info for url=%s", url)
        await status_message.edit_text(
            "ما قدرت أقرأ بيانات هذا المنتج (تغيّر شكل الصفحة)، جرب رابط ثاني.",
            reply_markup=cancel_keyboard(),
        )
        return

    await state.update_data(
        url=product.url,
        site_name=product.site,
        product_name=product.name,
        current_price=product.price,
        list_price=product.list_price,
        in_stock=product.in_stock,
    )
    await state.set_state(AddProduct.waiting_condition)

    price_line = f"{product.price} {product.currency}" if product.price is not None else "غير متوفر"
    stock_line = "متوفر ✅" if product.in_stock else "غير متوفر ❌"

    await status_message.edit_text(
        f"📦 {product.name}\n"
        f"💰 السعر: {price_line}\n"
        f"📍 الحالة: {stock_line}\n\n"
        "اختر نوع التتبع اللي تبيه:"
    )
    await message.answer("نوع التتبع:", reply_markup=condition_type_keyboard())


@router.callback_query(StateFilter(AddProduct.waiting_condition), F.data.startswith("cond:"))
async def process_condition(callback: CallbackQuery, state: FSMContext, pool: asyncpg.Pool) -> None:
    condition_type = callback.data.split(":", 1)[1]

    if condition_type == "target_reached":
        await state.update_data(condition_type=condition_type)
        await state.set_state(AddProduct.waiting_target_price)
        await callback.message.edit_text("أرسل السعر المستهدف (رقم فقط):")
        await callback.message.answer("تقدر تلغي بالزر:", reply_markup=cancel_keyboard())
        await callback.answer()
        return

    data = await state.get_data()
    await _save_tracking(callback, state, pool, condition_type, target_price=None, data=data)


@router.message(StateFilter(AddProduct.waiting_target_price))
async def process_target_price(message: Message, state: FSMContext, pool: asyncpg.Pool) -> None:
    raw = (message.text or "").strip().replace(",", "")
    try:
        target_price = Decimal(raw)
        if target_price <= 0:
            raise InvalidOperation
    except InvalidOperation:
        await message.answer("أرسل رقم صحيح أكبر من صفر للسعر المستهدف.", reply_markup=cancel_keyboard())
        return

    data = await state.get_data()
    await _save_tracking(message, state, pool, "target_reached", target_price, data)


async def _save_tracking(event, state: FSMContext, pool: asyncpg.Pool, condition_type: str, target_price, data: dict) -> None:
    user = await users_queries.get_or_create_user(pool, event.from_user.id)
    product = await products_queries.create_product(
        pool,
        url=data["url"],
        site_name=data["site_name"],
        product_name=data["product_name"],
        current_price=data["current_price"],
        list_price=data["list_price"],
        in_stock=data["in_stock"],
    )

    tracking = await tracking_queries.create_tracking(
        pool, user["id"], product["id"], condition_type, target_price
    )
    await state.clear()

    label = CONDITION_LABELS[condition_type]
    if tracking is None:
        text = f"أنت تتابع هذا المنتج أصلاً: {product['product_name']}"
    else:
        text = f"تم ✅ راح أبلغك عند: {label}\n📦 {product['product_name']}"

    if isinstance(event, CallbackQuery):
        await event.message.edit_text(text)
        await event.answer()
    else:
        await event.answer(text)
