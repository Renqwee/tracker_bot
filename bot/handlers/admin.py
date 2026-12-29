import asyncpg
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

import config
from bot.keyboards import CONDITION_LABELS
from db.queries import stats as stats_queries

router = Router(name="admin")


@router.message(Command("chatid"))
async def cmd_chatid(message: Message) -> None:
    await message.answer(f"chat_id: {message.chat.id}")


@router.message(Command("admin"))
async def cmd_admin(message: Message, pool: asyncpg.Pool) -> None:
    if message.from_user.id not in config.ADMIN_IDS:
        await message.answer("هذا الأمر للأدمن فقط.")
        return

    data = await stats_queries.get_dashboard_stats(pool)

    lines = [
        "📊 لوحة الإحصائيات",
        "",
        f"👥 عدد المستخدمين: {data['users_count']}",
        f"📦 عدد المنتجات المتتبعة: {data['products_count']}",
        f"🔔 عدد التتبعات النشطة: {data['active_trackings_count']}",
        f"💬 عدد الملاحظات المُرسلة: {data['feedback_count']}",
        "",
        "توزيع التتبعات النشطة حسب النوع:",
    ]
    for condition_type, label in CONDITION_LABELS.items():
        count = data["by_condition"].get(condition_type, 0)
        lines.append(f"  {label}: {count}")

    await message.answer("\n".join(lines))
