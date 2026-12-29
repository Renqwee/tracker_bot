import asyncpg
from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from db.queries import users as users_queries

router = Router(name="start")

HELP_TEXT = (
    "🤖 الأوامر المتاحة:\n\n"
    "/add — إضافة منتج جديد للتتبع (أرسل رابط من Amazon، Noon، Carrefour، Extra، Jarir، Nahdi، أو Lulu)\n"
    "/products — عرض منتجاتك المتتبعة، وتقدر تعدّل نوع التتبع أو تحذف من نفس القائمة\n"
    "/contact — أرسل اقتراح أو مشكلة لفريق الدعم مع تقييم\n"
    "/help — يعرض هذي الرسالة\n\n"
    "أنواع التتبع المتاحة:\n"
    "🔔 أي تغيير بالسعر\n"
    "📉 عند انخفاض السعر فقط\n"
    "🎯 عند الوصول لسعر مستهدف تحدده\n"
    "📦 عند تغيّر حالة التوفر (متوفر ↔ غير متوفر)\n\n"
    "أي خطوة تسويها تقدر تلغيها بزر ❌ إلغاء."
)


@router.message(CommandStart())
async def cmd_start(message: Message, pool: asyncpg.Pool) -> None:
    user = await users_queries.get_or_create_user(pool, message.from_user.id)

    if user["is_new"]:
        await users_queries.mark_not_new(pool, user["id"])
        text = (
            "أهلاً فيك! 👋\n\n"
            "أنا بوت تتبع أسعار المنتجات. أقدر أراقب لك سعر منتج من "
            "Amazon أو Noon أو Carrefour أو Extra أو Jarir أو Nahdi أو Lulu وأبلغك أول ما يصير تغيير.\n\n"
        ) + HELP_TEXT
    else:
        text = "أهلاً فيك مرة ثانية! 👋\n\n" + HELP_TEXT

    await message.answer(text)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT)
