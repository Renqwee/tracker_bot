import asyncpg
from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.keyboards import confirm_delete_keyboard
from db.queries import tracking as tracking_queries
from db.queries import users as users_queries

router = Router(name="delete_product")


@router.callback_query(F.data.startswith("delete:"))
async def cb_delete_start(callback: CallbackQuery, pool: asyncpg.Pool) -> None:
    tracking_id = int(callback.data.split(":", 1)[1])
    user = await users_queries.get_or_create_user(pool, callback.from_user.id)
    tracking = await tracking_queries.get_tracking_by_id(pool, tracking_id)

    if tracking is None or tracking["user_id"] != user["id"]:
        await callback.answer("هذا التتبع غير موجود أو مو تبعك.", show_alert=True)
        return

    await callback.message.edit_text(
        f"متأكد تبي تحذف تتبع {tracking['product_name'] or tracking['url']}؟",
        reply_markup=confirm_delete_keyboard(tracking_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("delconfirm:"))
async def cb_delete_confirm(callback: CallbackQuery, pool: asyncpg.Pool) -> None:
    tracking_id = int(callback.data.split(":", 1)[1])
    user = await users_queries.get_or_create_user(pool, callback.from_user.id)
    tracking = await tracking_queries.get_tracking_by_id(pool, tracking_id)

    if tracking is None or tracking["user_id"] != user["id"]:
        await callback.answer("هذا التتبع غير موجود أو مو تبعك.", show_alert=True)
        return

    await tracking_queries.delete_tracking(pool, tracking_id)
    await callback.message.edit_text("تم الحذف 🗑️")
    await callback.answer()


@router.callback_query(F.data == "delcancel")
async def cb_delete_cancel(callback: CallbackQuery) -> None:
    await callback.message.edit_text("تم إلغاء الحذف ✅")
    await callback.answer()
