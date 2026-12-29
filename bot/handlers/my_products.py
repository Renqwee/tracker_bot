from decimal import Decimal, InvalidOperation

import asyncpg
from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.keyboards import CONDITION_LABELS, cancel_keyboard, condition_type_keyboard, product_actions_keyboard
from bot.states import EditTracking
from db.queries import tracking as tracking_queries
from db.queries import users as users_queries

router = Router(name="my_products")


def format_product_card(row: asyncpg.Record) -> str:
    price_line = f"{row['current_price']}" if row["current_price"] is not None else "غير معروف"
    stock_line = "متوفر ✅" if row["in_stock"] else "غير متوفر ❌"
    condition_label = CONDITION_LABELS[row["condition_type"]]

    lines = [
        f"📦 {row['product_name'] or row['url']}",
        f"🔗 {row['site_name'] or '-'}",
        f"💰 السعر: {price_line}",
        f"📍 الحالة: {stock_line}",
        f"🔔 نوع التتبع: {condition_label}",
    ]
    if row["condition_type"] == "target_reached" and row["target_price"] is not None:
        lines.append(f"🎯 السعر المستهدف: {row['target_price']}")

    return "\n".join(lines)


async def render_products(message: Message, pool: asyncpg.Pool, user_id: int) -> None:
    trackings = await tracking_queries.get_trackings_for_user(pool, user_id)

    if not trackings:
        await message.answer("ما عندك منتجات متتبعة بعد. استخدم /add عشان تضيف منتج.")
        return

    for tracking in trackings:
        await message.answer(
            format_product_card(tracking),
            reply_markup=product_actions_keyboard(tracking["id"]),
        )


@router.message(Command("products"))
async def cmd_products(message: Message, pool: asyncpg.Pool) -> None:
    user = await users_queries.get_or_create_user(pool, message.from_user.id)
    await render_products(message, pool, user["id"])


async def _get_owned_tracking(callback: CallbackQuery, pool: asyncpg.Pool, tracking_id: int):
    user = await users_queries.get_or_create_user(pool, callback.from_user.id)
    tracking = await tracking_queries.get_tracking_by_id(pool, tracking_id)
    if tracking is None or tracking["user_id"] != user["id"]:
        await callback.answer("هذا التتبع غير موجود أو مو تبعك.", show_alert=True)
        return None
    return tracking


@router.callback_query(F.data.startswith("edit:"))
async def cb_edit_start(callback: CallbackQuery, state: FSMContext, pool: asyncpg.Pool) -> None:
    tracking_id = int(callback.data.split(":", 1)[1])
    tracking = await _get_owned_tracking(callback, pool, tracking_id)
    if tracking is None:
        return

    await state.update_data(tracking_id=tracking_id)
    await state.set_state(EditTracking.waiting_condition)
    await callback.message.edit_text(
        f"اختر نوع التتبع الجديد لـ {tracking['product_name'] or tracking['url']}:",
        reply_markup=condition_type_keyboard(),
    )
    await callback.answer()


@router.callback_query(StateFilter(EditTracking.waiting_condition), F.data.startswith("cond:"))
async def cb_edit_condition(callback: CallbackQuery, state: FSMContext, pool: asyncpg.Pool) -> None:
    condition_type = callback.data.split(":", 1)[1]
    data = await state.get_data()
    tracking_id = data["tracking_id"]

    if condition_type == "target_reached":
        await state.update_data(condition_type=condition_type)
        await state.set_state(EditTracking.waiting_target_price)
        await callback.message.edit_text("أرسل السعر المستهدف الجديد (رقم فقط):")
        await callback.message.answer("تقدر تلغي بالزر:", reply_markup=cancel_keyboard())
        await callback.answer()
        return

    await tracking_queries.update_tracking_condition(pool, tracking_id, condition_type, None)
    await state.clear()
    await callback.message.edit_text(f"تم التحديث ✅ نوع التتبع الجديد: {CONDITION_LABELS[condition_type]}")
    await callback.answer()


@router.message(StateFilter(EditTracking.waiting_target_price))
async def process_edit_target_price(message: Message, state: FSMContext, pool: asyncpg.Pool) -> None:
    raw = (message.text or "").strip().replace(",", "")
    try:
        target_price = Decimal(raw)
        if target_price <= 0:
            raise InvalidOperation
    except InvalidOperation:
        await message.answer("أرسل رقم صحيح أكبر من صفر للسعر المستهدف.", reply_markup=cancel_keyboard())
        return

    data = await state.get_data()
    tracking_id = data["tracking_id"]

    await tracking_queries.update_tracking_condition(pool, tracking_id, "target_reached", target_price)
    await state.clear()
    await message.answer(f"تم التحديث ✅ السعر المستهدف الجديد: {target_price}")
