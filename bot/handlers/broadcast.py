import asyncio
import logging

import asyncpg
from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import config
from bot.keyboards import broadcast_confirm_keyboard, cancel_keyboard
from bot.states import Broadcast
from db.queries import users as users_queries

logger = logging.getLogger(__name__)

router = Router(name="broadcast")


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, state: FSMContext) -> None:
    if message.from_user.id not in config.ADMIN_IDS:
        await message.answer("هذا الأمر للأدمن فقط.")
        return

    await state.set_state(Broadcast.waiting_message)
    await message.answer(
        "اكتب الرسالة اللي تبي ترسلها لجميع المستخدمين:",
        reply_markup=cancel_keyboard(),
    )


@router.message(StateFilter(Broadcast.waiting_message))
async def process_broadcast_message(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text:
        await message.answer("أرسل نص الرسالة من فضلك.", reply_markup=cancel_keyboard())
        return

    await state.update_data(broadcast_text=text)
    await state.set_state(Broadcast.confirming)
    await message.answer(
        f"📢 معاينة الرسالة:\n\n{text}\n\nراح تُرسل لجميع المستخدمين. متأكد؟",
        reply_markup=broadcast_confirm_keyboard(),
    )


@router.callback_query(StateFilter(Broadcast.confirming), F.data == "broadcast_confirm")
async def confirm_broadcast(
    callback: CallbackQuery, state: FSMContext, pool: asyncpg.Pool, bot: Bot
) -> None:
    data = await state.get_data()
    text = data["broadcast_text"]
    await state.clear()

    await callback.message.edit_text("⏳ جاري الإرسال...")
    await callback.answer()

    telegram_ids = await users_queries.get_all_telegram_ids(pool)

    sent = 0
    failed = 0
    for telegram_id in telegram_ids:
        try:
            await bot.send_message(telegram_id, text)
            sent += 1
        except Exception:
            failed += 1
            logger.warning("Broadcast failed for telegram_id=%s", telegram_id)
        await asyncio.sleep(0.05)

    await callback.message.answer(f"تم الإرسال ✅\nنجح: {sent}\nفشل: {failed}")
