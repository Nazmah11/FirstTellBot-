# ============================================
# ربات فروشگاهی — فاز ۵ (کامل + بازگشت‌های درست)
# ============================================

from pyrogram import Client, filters
from pyrogram.connection import SOCKS5Proxy
from pyrogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from config import (
    bot_token, api_id, api_hash, use_proxy,
    proxy_host, proxy_port, admin_id,
    card_number, card_holder,
)
from keyboards import (
    main_menu_keyboard, back_to_menu_keyboard,
    admin_panel_keyboard, confirm_add_keyboard,
    cart_keyboard, payment_method_keyboard,
    confirm_receipt_keyboard, ship_order_keyboard,
)
from database import (
    init_db, init_cart_db, init_payments_db,
    add_product, get_products, count_products,
    get_cart_item, add_to_cart, get_cart,
    remove_from_cart, create_order,
    create_payment, get_payment_by_authority,
    complete_payment, get_order,
    set_order_address, set_order_status,
    get_confirmed_orders, get_order_items,
    get_connection,
)
from payment import create_payment_link, verify_payment


# --- پروکسی ---
if use_proxy:
    proxy = SOCKS5Proxy(hostname=proxy_host, port=proxy_port)
else:
    proxy = None


# --- کلاینت ---
app = Client(
    "first_tell_bot",
    api_id=api_id,
    api_hash=api_hash,
    bot_token=bot_token,
    proxy=proxy,
)


# دیکشنری‌های موقت
adding_product = {}
waiting_for_address = {}


# ============================================
# /start
# ============================================
@app.on_message(filters.command("start"))
async def start_handler(client, message):
    await message.reply_text(
        "🛍️ **به فروشگاه خوش آمدید!**\n\n"
        "لطفاً یک گزینه را انتخاب کنید:",
        reply_markup=main_menu_keyboard(),
    )


# ============================================
# /admin
# ============================================
@app.on_message(filters.command("admin") & filters.user(admin_id))
async def admin_handler(client, message):
    await message.reply_text(
        "⚙️ **پنل ادمین**\n\nیک گزینه را انتخاب کنید:",
        reply_markup=admin_panel_keyboard(),
    )


# ============================================
# /orders — سفارش‌های آماده ارسال
# ============================================
@app.on_message(filters.command("orders") & filters.user(admin_id))
async def orders_handler(client, message):
    orders = get_confirmed_orders()
    back_kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel")],
    ])

    if not orders:
        await message.reply_text(
            "📭 هیچ سفارش آماده ارسالی نیست.", reply_markup=back_kb
        )
        return

    text = "📋 **سفارش‌های آماده ارسال:**\n\n"
    for o in orders:
        text += (
            f"🆔 `{o['id']}` — کاربر `{o['user_id']}`\n"
            f"💰 {o['total_price']:,} تومان\n"
        )
        if o["address"]:
            text += f"📍 {o['address'][:60]}\n"
        else:
            text += "⚠️ آدرس ثبت نشده\n"
        text += "\n"

    await message.reply_text(text, reply_markup=back_kb)


# ============================================
# /ship <order_id>
# ============================================
@app.on_message(filters.command("ship") & filters.user(admin_id))
async def ship_handler(client, message):
    try:
        order_id = int(message.command[1])
    except (IndexError, ValueError):
        await message.reply_text("استفاده: `/ship <order_id>`")
        return

    order = get_order(order_id)
    if not order:
        await message.reply_text("❌ سفارش پیدا نشد.")
        return
    if not order["address"]:
        await message.reply_text("❌ آدرس ثبت نشده.")
        return

    set_order_status(order_id, "shipped")
    await message.reply_text(f"✅ سفارش `{order_id}` ارسال شد.")

    try:
        await client.send_message(
            order["user_id"],
            f"📦 **سفارش شما ارسال شد!**\n\n"
            f"🆔 سفارش: `{order_id}`\n"
            f"به‌زودی به دست شما می‌رسد.",
        )
    except Exception:
        pass


# ============================================
# /deliver <order_id>
# ============================================
@app.on_message(filters.command("deliver") & filters.user(admin_id))
async def deliver_handler(client, message):
    try:
        order_id = int(message.command[1])
    except (IndexError, ValueError):
        await message.reply_text("استفاده: `/deliver <order_id>`")
        return

    order = get_order(order_id)
    if not order:
        await message.reply_text("❌ سفارش پیدا نشد.")
        return

    set_order_status(order_id, "delivered")
    await message.reply_text(f"✅ سفارش `{order_id}` تحویل شد.")

    try:
        await client.send_message(
            order["user_id"],
            f"✅ **سفارش شما تحویل داده شد!**\n\n"
            f"🆔 سفارش: `{order_id}`\n"
            f"از خرید شما سپاسگزاریم. 🙏",
        )
    except Exception:
        pass


# ============================================
# افزودن محصول (ادمین)
# ============================================
@app.on_message(
    filters.user(admin_id) & filters.text
    & ~filters.command(["start", "admin", "orders", "ship", "deliver"])
)
async def add_product_step(client, message):
    user_id = message.from_user.id
    if user_id not in adding_product:
        return

    step = adding_product[user_id]["step"]

    if step == "name":
        adding_product[user_id]["name"] = message.text
        adding_product[user_id]["step"] = "price"
        await message.reply_text("💰 قیمت را به تومان وارد کنید:")

    elif step == "price":
        if not message.text.isdigit():
            await message.reply_text("❌ فقط عدد وارد کنید.")
            return
        adding_product[user_id]["price"] = int(message.text)
        adding_product[user_id]["step"] = "description"
        await message.reply_text("📝 توضیحات را وارد کنید (یا `-`):")

    elif step == "description":
        desc = "" if message.text == "-" else message.text
        d = adding_product[user_id]
        product_id = add_product(d["name"], d["price"], desc)
        del adding_product[user_id]
        await message.reply_text(
            f"✅ محصول فیزیکی اضافه شد! 🆔 `{product_id}`",
            reply_markup=admin_panel_keyboard(),
        )


# ============================================
# دریافت متن (آدرس یا کد پیگیری)
# ============================================
@app.on_message(
    filters.text
    & ~filters.command(["start", "admin", "orders", "ship", "deliver"])
)
async def receive_text(client, message):
    user_id = message.from_user.id
    text = message.text.strip()

    # کد پیگیری زرین‌پال
    if len(text) >= 30 and text[0] in "AS":
        await handle_tracking_code(client, message)
        return

    # آدرس
    if user_id in waiting_for_address:
        order_id = waiting_for_address[user_id]
        set_order_address(order_id, text)
        del waiting_for_address[user_id]

        await message.reply_text(
            "✅ آدرس شما ذخیره شد.\nسفارش شما آماده ارسال است.",
            reply_markup=main_menu_keyboard(),
        )

        try:
            await client.send_message(
                admin_id,
                f"📦 **آدرس جدید**\n\n"
                f"🆔 سفارش: `{order_id}`\n"
                f"👤 کاربر: `{user_id}`\n\n"
                f"📍 آدرس:\n{text}\n\n"
                f"برای ارسال: `/ship {order_id}`",
                reply_markup=ship_order_keyboard(order_id),
            )
        except Exception:
            pass


# ============================================
# پردازش کد پیگیری زرین‌پال
# ============================================
async def handle_tracking_code(client, message):
    user_id = message.from_user.id
    text = message.text.strip()

    payment = get_payment_by_authority(text)
    if not payment:
        await message.reply_text("❌ کد پیگیری نامعتبر است.")
        return
    if payment["status"] == "paid":
        await message.reply_text("⚠️ این پرداخت قبلاً تأیید شده.")
        return

    success, ref_id = await verify_payment(text, payment["amount"])
    if not success:
        await message.reply_text("❌ پرداخت تأیید نشد.")
        return

    order_id = complete_payment(text, ref_id)
    waiting_for_address[user_id] = order_id

    await message.reply_text(
        f"✅ **پرداخت موفق!**\n\n"
        f"🆔 سفارش: `{order_id}`\n"
        f"📋 کد پیگیری: `{ref_id}`\n\n"
        f"لطفاً **آدرس کامل پستی** خود را ارسال کنید:\n"
        f"(نام، خیابان، شهر، کد پستی، شماره تماس)",
    )

    try:
        await client.send_message(
            admin_id,
            f"💰 **پرداخت موفق!**\n\n"
            f"🆔 سفارش: `{order_id}`\n"
            f"👤 کاربر: `{user_id}`\n"
            f"📋 کد: `{ref_id}`",
        )
    except Exception:
        pass


# ============================================
# دریافت رسید کارت به کارت
# ============================================
@app.on_message(filters.photo)
async def receive_receipt(client, message):
    user_id = message.from_user.id
    if user_id == admin_id:
        return

    try:
        file_id = message.photo.file_id

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM orders WHERE user_id = ? AND status = 'pending' "
            "ORDER BY id DESC LIMIT 1",
            (user_id,),
        )
        row = cursor.fetchone()
        conn.close()

        order_id = row["id"] if row else 0

        await client.send_photo(
            chat_id=admin_id,
            photo=file_id,
            caption=(
                f"🧾 **رسید جدید**\n"
                f"👤 کاربر: `{user_id}`\n"
                f"🆔 سفارش: `{order_id}`"
            ),
            reply_markup=confirm_receipt_keyboard(user_id, order_id),
        )

        await message.reply_text(
            "✅ رسید دریافت شد.\nپس از تأیید ادمین، سفارش پردازش می‌شود.",
            reply_markup=main_menu_keyboard(),
        )
    except Exception as e:
        await message.reply_text(f"❌ خطا: {e}")


# ============================================
# هندلر کلیک دکمه‌ها
# ============================================
@app.on_callback_query()
async def callback_handler(client, callback: CallbackQuery):
    await callback.answer()
    data = callback.data
    user_id = callback.from_user.id

    # --- منوی اصلی ---
    if data == "menu_main":
        await callback.message.edit_text(
            "🛍️ **به فروشگاه خوش آمدید!**\n\nلطفاً یک گزینه را انتخاب کنید:",
            reply_markup=main_menu_keyboard(),
        )

    # --- لیست محصولات (کاربر) ---
    elif data == "menu_products":
        await show_products_page(callback, page=0, is_admin=False)

    # --- سبد ---
    elif data == "menu_cart":
        await show_cart(callback, user_id)

    # --- پشتیبانی ---
    elif data == "menu_support":
        await callback.message.edit_text(
            "📞 **پشتیبانی**\n\nبه آیدی @YourSupport پیام دهید.",
            reply_markup=back_to_menu_keyboard(),
        )

    # --- پنل ادمین ---
    elif data == "admin_panel":
        if user_id != admin_id:
            return
        await callback.message.edit_text(
            "⚙️ **پنل ادمین**\n\nیک گزینه را انتخاب کنید:",
            reply_markup=admin_panel_keyboard(),
        )

    elif data == "admin_add":
        if user_id != admin_id:
            return
        adding_product[user_id] = {"step": "name"}
        await callback.message.edit_text("📝 نام محصول را وارد کنید:")

    elif data == "admin_list":
        if user_id != admin_id:
            return
        await show_products_page(callback, page=0, is_admin=True)

    elif data == "admin_orders":
        if user_id != admin_id:
            return
        await show_admin_orders(callback)

    # --- صفحه‌بندی (کاربر) ---
    elif data.startswith("page_"):
        page = int(data.split("_")[1])
        await show_products_page(callback, page=page, is_admin=False)

    # --- صفحه‌بندی (ادمین) ---
    elif data.startswith("admin_page_"):
        page = int(data.split("_")[2])
        await show_products_page(callback, page=page, is_admin=True)

    # --- افزودن به سبد ---
    elif data.startswith("add_"):
        product_id = int(data.split("_")[1])
        existing = get_cart_item(user_id, product_id)
        if existing is None:
            add_to_cart(user_id, product_id)
            await callback.answer("✅ به سبد اضافه شد", show_alert=True)
        else:
            await callback.message.edit_text(
                f"⚠️ این محصول قبلاً در سبد شماست "
                f"(تعداد: {existing['quantity']}).\n\n"
                f"یک عدد دیگر اضافه شود؟",
                reply_markup=confirm_add_keyboard(product_id),
            )

    # --- تأیید افزودن ---
    elif data.startswith("confirm_add_"):
        product_id = int(data.split("_")[2])
        status, new_qty = add_to_cart(user_id, product_id)
        await callback.answer(f"✅ تعداد به {new_qty} رسید", show_alert=True)
        await show_products_page(callback, page=0, is_admin=False)

    # --- حذف از سبد ---
    elif data.startswith("remove_"):
        cart_id = int(data.split("_")[1])
        status, new_qty = remove_from_cart(cart_id)
        if status == "decreased":
            await callback.answer(f"✅ باقی: {new_qty}", show_alert=True)
        elif status == "removed":
            await callback.answer("✅ حذف شد", show_alert=True)
        await show_cart(callback, user_id)

    # --- ثبت سفارش ---
    elif data == "checkout":
        result = create_order(user_id)
        if not result:
            await callback.answer("سبد خالی است", show_alert=True)
            return
        order_id, total = result
        await callback.message.edit_text(
            f"✅ **سفارش ثبت شد!**\n\n"
            f"🆔 شماره سفارش: `{order_id}`\n"
            f"💰 مبلغ: {total:,} تومان\n\n"
            f"روش پرداخت را انتخاب کنید:",
            reply_markup=payment_method_keyboard(order_id),
        )

    # --- تأیید رسید (ادمین) ---
    elif data.startswith("admin_confirm_"):
        if user_id != admin_id:
            return
        parts = data.split("_")
        target_user = int(parts[2])
        order_id = int(parts[3])

        set_order_status(order_id, "confirmed")
        waiting_for_address[target_user] = order_id

        await callback.message.edit_caption(
            caption=f"✅ تأیید شد — سفارش `{order_id}`"
        )

        try:
            await client.send_message(
                target_user,
                f"✅ **پرداخت شما تأیید شد!**\n"
                f"🆔 سفارش: `{order_id}`\n\n"
                f"لطفاً **آدرس کامل پستی** خود را ارسال کنید:",
            )
        except Exception:
            pass

    # --- رد رسید (ادمین) ---
    elif data.startswith("admin_reject_"):
        if user_id != admin_id:
            return
        parts = data.split("_")
        target_user = int(parts[2])
        order_id = int(parts[3])

        set_order_status(order_id, "rejected")
        await callback.message.edit_caption(
            caption=f"❌ رد شد — سفارش `{order_id}`"
        )

        try:
            await client.send_message(
                target_user,
                f"❌ **پرداخت شما تأیید نشد.**\n"
                f"🆔 سفارش: `{order_id}`\n\n"
                f"لطفاً با پشتیبانی تماس بگیرید.",
            )
        except Exception:
            pass

    # --- ارسال سفارش (ادمین) ---
    elif data.startswith("admin_ship_"):
        if user_id != admin_id:
            return
        order_id = int(data.split("_")[2])
        order = get_order(order_id)
        if not order:
            return

        set_order_status(order_id, "shipped")
        await callback.answer("✅ ارسال شد", show_alert=True)
        await callback.message.edit_caption(
            caption=f"📦 سفارش `{order_id}` ارسال شد."
        )

        try:
            await client.send_message(
                order["user_id"],
                f"📦 **سفارش شما ارسال شد!**\n\n"
                f"🆔 سفارش: `{order_id}`\n"
                f"به‌زودی به دست شما می‌رسد.",
            )
        except Exception:
            pass

    # --- پرداخت زرین‌پال ---
    elif data.startswith("pay_zarinpal_"):
        order_id = int(data.split("_")[2])
        order = get_order(order_id)
        if not order:
            return

        total = order["total_price"]
        authority, payment_url = await create_payment_link(
            order_id, total, f"سفارش #{order_id}"
        )
        if not authority:
            await callback.message.edit_text(
                "❌ خطا در ساخت لینک پرداخت.",
                reply_markup=back_to_menu_keyboard(),
            )
            return

        create_payment(order_id, user_id, total, "zarinpal", authority)
        await callback.message.edit_text(
            f"💳 **پرداخت آنلاین**\n\n"
            f"🆔 سفارش: `{order_id}`\n"
            f"💰 مبلغ: {total:,} تومان\n\n"
            f"روی دکمه زیر بزنید و پرداخت کنید.\n"
            f"بعد از پرداخت، کد پیگیری (با A یا S) را به ربات بفرستید.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("💳 پرداخت", url=payment_url)],
            ]),
        )

    # --- پرداخت کارت به کارت ---
    elif data.startswith("pay_card_"):
        order_id = int(data.split("_")[2])
        order = get_order(order_id)
        if not order:
            return

        total = order["total_price"]
        create_payment(order_id, user_id, total, "card")
        await callback.message.edit_text(
            f"🏦 **پرداخت کارت به کارت**\n\n"
            f"🆔 سفارش: `{order_id}`\n"
            f"💰 مبلغ: **{total:,} تومان**\n\n"
            f"📋 شماره کارت:\n`{card_number}`\n"
            f"👤 به نام: {card_holder}\n\n"
            f"بعد از واریز، **تصویر رسید** را به ربات بفرستید.",
        )


# ============================================
# نمایش لیست محصولات (کاربر/ادمین)
# ============================================
async def show_products_page(callback, page=0, is_admin=False):
    per_page = 5
    total = count_products()

    back_btn = "admin_panel" if is_admin else "menu_main"
    back_text = "🔙 بازگشت به پنل" if is_admin else "🔙 بازگشت"

    if total == 0:
        await callback.message.edit_text(
            "📦 هنوز محصولی اضافه نشده است.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(back_text, callback_data=back_btn)]
            ]),
        )
        return

    total_pages = (total + per_page - 1) // per_page
    products = get_products(limit=per_page, offset=page * per_page)

    text = "📦 **لیست محصولات**\n\n"
    for p in products:
        text += f"🆔 `{p['id']}` — **{p['name']}**\n"
        text += f"💰 {p['price']:,} تومان\n"
        if p["description"]:
            text += f"📝 {p['description']}\n"
        text += "\n"

    buttons = []
    if not is_admin:
        for p in products:
            buttons.append([
                InlineKeyboardButton(
                    f"➕ {p['name']}",
                    callback_data=f"add_{p['id']}",
                )
            ])

    nav = []
    page_prefix = "admin_page_" if is_admin else "page_"
    if page > 0:
        nav.append(InlineKeyboardButton(
            "⬅️ قبلی", callback_data=f"{page_prefix}{page-1}"
        ))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(
            "بعدی ➡️", callback_data=f"{page_prefix}{page+1}"
        ))
    if nav:
        buttons.append(nav)

    buttons.append([InlineKeyboardButton(back_text, callback_data=back_btn)])
    await callback.message.edit_text(
        text, reply_markup=InlineKeyboardMarkup(buttons)
    )


# ============================================
# نمایش سبد
# ============================================
async def show_cart(callback, user_id):
    items = get_cart(user_id)
    if not items:
        await callback.message.edit_text(
            "🛒 **سبد خرید**\n\nسبد خالی است.",
            reply_markup=cart_keyboard([]),
        )
        return

    total = sum(item["price"] * item["quantity"] for item in items)
    text = "🛒 **سبد خرید شما**\n\n"
    for item in items:
        line_total = item["price"] * item["quantity"]
        text += f"• {item['name']} ×{item['quantity']} = {line_total:,} تومان\n"
    text += f"\n💰 **جمع کل: {total:,} تومان**"

    await callback.message.edit_text(text, reply_markup=cart_keyboard(items))


# ============================================
# نمایش سفارش‌های آماده ارسال (ادمین)
# ============================================
async def show_admin_orders(callback):
    orders = get_confirmed_orders()

    back_kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel")],
    ])

    if not orders:
        await callback.message.edit_text(
            "📭 هیچ سفارش آماده ارسالی نیست.",
            reply_markup=back_kb,
        )
        return

    text = "📋 **سفارش‌های آماده ارسال:**\n\n"
    for o in orders:
        text += (
            f"🆔 `{o['id']}` — کاربر `{o['user_id']}`\n"
            f"💰 {o['total_price']:,} تومان\n"
        )
        if o["address"]:
            text += f"📍 {o['address'][:60]}\n"
        else:
            text += "⚠️ آدرس ثبت نشده\n"
        text += "\n"

    await callback.message.edit_text(text, reply_markup=back_kb)


# ============================================
# راه‌اندازی
# ============================================
if __name__ == "__main__":
    init_db()
    init_cart_db()
    init_payments_db()
    print("🚀 ربات در حال اجراست...")
    app.run()