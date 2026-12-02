# ============================================
# تنظیمات ربات — نسخه سرور
# ============================================

import os

# --- توکن و API ---
bot_token = os.getenv("BOT_TOKEN", "توکن_پیش‌فرض")
api_id = int(os.getenv("API_ID", "0"))
api_hash = os.getenv("API_HASH", "")
admin_id = int(os.getenv("ADMIN_ID", "0"))

# --- پروکسی (روی سرور لازم نیست) ---
use_proxy = False
proxy_host = "127.0.0.1"
proxy_port = 10808

# --- دیتابیس (با Volume ماندگار) ---
db_name = "/data/shop.db"

# --- زرین‌پال ---
zarinpal_sandbox = True
if zarinpal_sandbox:
    zarinpal_merchant_id = "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
    zarinpal_base_url = "https://sandbox.zarinpal.com"
else:
    zarinpal_merchant_id = os.getenv("ZARINPAL_MERCHANT_ID", "")
    zarinpal_base_url = "https://payment.zarinpal.com"

zarinpal_callback_url = os.getenv("ZARINPAL_CALLBACK_URL", "https://httpbin.org/get")

# --- کارت به کارت ---
card_number = os.getenv("CARD_NUMBER", "6037-XXXX-XXXX-XXXX")
card_holder = os.getenv("CARD_HOLDER", "نام شما")