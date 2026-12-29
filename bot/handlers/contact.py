import logging

import asyncpg
from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import config
from bot.keyboards import cancel_keyboard, rating_keyboard
from bot.states import ContactUs
from db.queries import feedback as feedback_queries
from db.queries import users as users_queries

logger = logging.getLogger(__name__)

router = Router(name="contact")


@router.message(Command("contact"))
async def cmd_contact(message: Message, state: FSMContext) -> None:
    await state.set_state(ContactUs.waiting_message)
    await message.answer(
        "اكتب اقتراحك أو المشكلة اللي تواجهها وبنوصلها لفريق الدعم:",
        reply_markup=cancel_keyboard(),
    )


@router.message(StateFilter(ContactUs.waiting_message))
async def process_contact_message(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text:
        await message.answer("أرسل نص الرسالة من فضلك.", reply_markup=cancel_keyboard())
        return

    await state.update_data(feedback_message=text)
    await state.set_state(ContactUs.waiting_rating)
    await message.answer(
        "شكراً! قيّم تجربتك مع البوت من 1 إلى 5 نجوم:",
        reply_markup=rating_keyboard(),
    )


@router.callback_query(StateFilter(ContactUs.waiting_rating), F.data.startswith("rate:"))
async def process_rating(
    callback: CallbackQuery, state: FSMContext, pool: asyncpg.Pool, bot: Bot
) -> None:
    rating = int(callback.data.split(":", 1)[1])
    data = await state.get_data()
    feedback_message = data["feedback_message"]

    user = await users_queries.get_or_create_user(pool, callback.from_user.id)
    await feedback_queries.create_feedback(pool, user["id"], feedback_message, rating)
    await state.clear()

    await callback.message.edit_text("تم إرسال ملاحظتك ✅ شكراً لتواصلك معنا!")
    await callback.answer()

    if config.ADMIN_GROUP_ID is None:
        logger.warning("ADMIN_GROUP_ID is not set in .env, feedback will not be forwarded to the admin group")
        return

    sender_name = callback.from_user.full_name
    username_line = f"@{callback.from_user.username}" if callback.from_user.username else "بدون يوزرنيم"

    group_text = (
        f"📬 ملاحظة جديدة\n"
        f"👤 {sender_name} ({username_line})\n"
        f"🆔 {callback.from_user.id}\n"
        f"⭐ التقييم: {'⭐' * rating}\n\n"
        f"{feedback_message}"
    )

    try:
        await bot.send_message(config.ADMIN_GROUP_ID, group_text)
    except Exception:
        logger.exception("Failed to forward feedback to the admin group")
