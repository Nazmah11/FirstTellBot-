# ============================================
# فایل کیبوردهای ربات
# نسخه فاز ۵ (با دکمه تأیید رسید)
# ============================================

from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton


# --------------------------------------------
# منوی اصلی
# --------------------------------------------
def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🛍️ مشاهده محصولات", callback_data="menu_products"),
            InlineKeyboardButton("🛒 سبد خرید", callback_data="menu_cart"),
        ],
        [
            InlineKeyboardButton("📞 پشتیبانی", callback_data="menu_support"),
        ],
    ])


# --------------------------------------------
# بازگشت به منو
# --------------------------------------------
def back_to_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_main")],
    ])


# --------------------------------------------
# پنل ادمین
# --------------------------------------------
def admin_panel_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ افزودن محصول", callback_data="admin_add")],
        [InlineKeyboardButton("📋 لیست محصولات", callback_data="admin_list")],
        [InlineKeyboardButton("📦 سفارش‌های آماده ارسال", callback_data="admin_orders")],
        [InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_main")],
    ])


# --------------------------------------------
# تأیید افزودن دوباره
# --------------------------------------------
def confirm_add_keyboard(product_id):
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✅ بله، اضافه کن",
                callback_data=f"confirm_add_{product_id}",
            ),
            InlineKeyboardButton("❌ نه", callback_data="menu_products"),
        ],
    ])


# --------------------------------------------
# سبد خرید
# --------------------------------------------
def cart_keyboard(cart_items):
    buttons = []

    if cart_items:
        for item in cart_items:
            buttons.append([
                InlineKeyboardButton(
                    f"❌ {item['name']} (×{item['quantity']})",
                    callback_data=f"remove_{item['id']}",
                )
            ])

        buttons.append([
            InlineKeyboardButton("✅ ثبت سفارش", callback_data="checkout"),
        ])
        buttons.append([
            InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_main"),
        ])
    else:
        buttons.append([
            InlineKeyboardButton("🛍️ مشاهده محصولات", callback_data="menu_products"),
            InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_main"),
        ])

    return InlineKeyboardMarkup(buttons)


# --------------------------------------------
# روش پرداخت
# --------------------------------------------
def payment_method_keyboard(order_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 پرداخت آنلاین (زرین‌پال)", callback_data=f"pay_zarinpal_{order_id}")],
        [InlineKeyboardButton("🏦 کارت به کارت", callback_data=f"pay_card_{order_id}")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")],
    ])


# --------------------------------------------
# تأیید رسید (ادمین) — با یک دکمه
# --------------------------------------------
def confirm_receipt_keyboard(user_id, order_id):
    """
    دکمه تأیید رسید برای ادمین.
    با یک کلیک، سفارش confirmed می‌شود.
    """
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "✅ تأیید پرداخت",
            callback_data=f"admin_confirm_{user_id}_{order_id}",
        )],
        [InlineKeyboardButton(
            "❌ رد پرداخت",
            callback_data=f"admin_reject_{user_id}_{order_id}",
        )],
    ])


# --------------------------------------------
# دکمه ارسال سفارش (ادمین)
# --------------------------------------------
def ship_order_keyboard(order_id):
    """دکمه «ارسال شد» برای ادمین."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "📦 ارسال شد",
            callback_data=f"admin_ship_{order_id}",
        )],
    ])