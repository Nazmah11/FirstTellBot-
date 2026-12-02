# ============================================
# فایل پرداخت زرین‌پال
# با aiohttp (بدون نیاز به irgateway)
# پشتیبانی از Sandbox و Real
# ============================================

import aiohttp
from config import (
    zarinpal_merchant_id,
    zarinpal_base_url,
    zarinpal_callback_url,
)


# --------------------------------------------
# ساخت لینک پرداخت
# --------------------------------------------
async def create_payment_link(order_id, amount_toman, description="سفارش"):
    """
    لینک پرداخت زرین‌پال می‌سازد.
    خروجی: (authority, payment_url) یا (None, None)
    """
    # آدرس API
    url = f"{zarinpal_base_url}/pg/v4/payment/request.json"

    # داده‌های ارسالی
    # نکته: زرین‌پال مبلغ را به ریال می‌گیرد (تومان × 10)
    payload = {
        "merchant_id": zarinpal_merchant_id,
        "amount": amount_toman * 10,
        "description": description,
        "callback_url": zarinpal_callback_url,
        "metadata": {"order_id": str(order_id)},
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as resp:
                result = await resp.json()

        # بررسی موفقیت
        if result.get("data") and result["data"].get("code") == 100:
            authority = result["data"]["authority"]
            # آدرس پرداخت
            payment_url = f"{zarinpal_base_url}/pg/StartPay/{authority}"
            return authority, payment_url
        else:
            print(f"❌ خطا در ساخت لینک: {result}")
            return None, None

    except Exception as e:
        print(f"❌ خطای شبکه: {e}")
        return None, None


# --------------------------------------------
# تأیید پرداخت
# --------------------------------------------
async def verify_payment(authority, amount_toman):
    """
    پرداخت را تأیید می‌کند.
    خروجی: (موفق؟, ref_id)
    """
    url = f"{zarinpal_base_url}/pg/v4/payment/verify.json"

    payload = {
        "merchant_id": zarinpal_merchant_id,
        "amount": amount_toman * 10,
        "authority": authority,
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as resp:
                result = await resp.json()

        # کد 100 = موفق (اولین بار)
        # کد 101 = قبلاً تأیید شده (هم موفق حساب می‌شود)
        if result.get("data") and result["data"].get("code") in (100, 101):
            ref_id = result["data"].get("ref_id", "")
            return True, str(ref_id)
        else:
            print(f"❌ خطا در تأیید: {result}")
            return False, None

    except Exception as e:
        print(f"❌ خطای شبکه: {e}")
        return False, None


# --------------------------------------------
# استعلام وضعیت (اختیاری)
# --------------------------------------------
async def inquiry_payment(authority):
    """
    وضعیت تراکنش را استعلام می‌کند (بدون verify).
    خروجی: status یا None
    """
    url = f"{zarinpal_base_url}/pg/v4/payment/inquiry.json"

    payload = {
        "merchant_id": zarinpal_merchant_id,
        "authority": authority,
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as resp:
                result = await resp.json()

        if result.get("data"):
            return result["data"].get("status")  # PAID, VERIFIED, ...
        return None

    except Exception:
        return None