from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

CONDITION_LABELS = {
    "any_change": "🔔 أي تغيير بالسعر",
    "price_dropped": "📉 عند انخفاض السعر",
    "target_reached": "🎯 عند الوصول لسعر معين",
    "stock_change": "📦 عند تغيّر التوفر",
}


def cancel_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ إلغاء", callback_data="cancel")
    return builder.as_markup()


def condition_type_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for value, label in CONDITION_LABELS.items():
        builder.button(text=label, callback_data=f"cond:{value}")
    builder.button(text="❌ إلغاء", callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()


def product_actions_keyboard(tracking_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ تغيير نوع التتبع", callback_data=f"edit:{tracking_id}")
    builder.button(text="🗑️ حذف", callback_data=f"delete:{tracking_id}")
    builder.adjust(2)
    return builder.as_markup()


def confirm_delete_keyboard(tracking_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ تأكيد الحذف", callback_data=f"delconfirm:{tracking_id}")
    builder.button(text="❌ إلغاء", callback_data="delcancel")
    builder.adjust(1)
    return builder.as_markup()


def rating_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for n in range(1, 6):
        builder.button(text="⭐" * n, callback_data=f"rate:{n}")
    builder.adjust(1)
    return builder.as_markup()


def broadcast_confirm_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ تأكيد الإرسال", callback_data="broadcast_confirm")
    builder.button(text="❌ تراجع", callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()
