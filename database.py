# ============================================
# فایل دیتابیس ربات
# نسخه فاز ۵ (با address و وضعیت‌ها)
# ============================================

import sqlite3
from config import db_name


# --------------------------------------------
# اتصال به دیتابیس
# --------------------------------------------
def get_connection():
    conn = sqlite3.connect(db_name)
    conn.row_factory = sqlite3.Row
    return conn


# --------------------------------------------
# ساخت جدول محصولات
# --------------------------------------------
def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price INTEGER NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    print("✅ جدول محصولات آماده است.")


# --------------------------------------------
# ساخت جدول سبد و سفارش‌ها (نسخه ۵)
# --------------------------------------------
def init_cart_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER DEFAULT 1,
            UNIQUE(user_id, product_id)
        )
    """)

    # orders با ستون address
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            total_price INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            price INTEGER NOT NULL,
            quantity INTEGER DEFAULT 1
        )
    """)

    conn.commit()
    conn.close()
    print("✅ جدول سبد خرید و سفارش‌ها آماده است.")


# --------------------------------------------
# ساخت جدول پرداخت‌ها
# --------------------------------------------
def init_payments_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            method TEXT DEFAULT 'zarinpal',
            authority TEXT,
            ref_id TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    print("✅ جدول پرداخت‌ها آماده است.")


# --------------------------------------------
# افزودن محصول
# --------------------------------------------
def add_product(name, price, description=""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO products (name, price, description) VALUES (?, ?, ?)",
        (name, price, description),
    )
    conn.commit()
    product_id = cursor.lastrowid
    conn.close()
    return product_id


# --------------------------------------------
# لیست محصولات
# --------------------------------------------
def get_products(limit=5, offset=0):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM products ORDER BY id DESC LIMIT ? OFFSET ?",
        (limit, offset),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


# --------------------------------------------
# تعداد محصولات
# --------------------------------------------
def count_products():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM products")
    count = cursor.fetchone()[0]
    conn.close()
    return count


# --------------------------------------------
# گرفتن محصول
# --------------------------------------------
def get_product(product_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    conn.close()
    return row


# --------------------------------------------
# بررسی وجود محصول در سبد
# --------------------------------------------
def get_cart_item(user_id, product_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM cart WHERE user_id = ? AND product_id = ?",
        (user_id, product_id),
    )
    row = cursor.fetchone()
    conn.close()
    return row


# --------------------------------------------
# افزودن به سبد
# --------------------------------------------
def add_to_cart(user_id, product_id):
    conn = get_connection()
    cursor = conn.cursor()
    existing = get_cart_item(user_id, product_id)

    if existing is None:
        cursor.execute(
            "INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, 1)",
            (user_id, product_id),
        )
        conn.commit()
        conn.close()
        return "new", 1
    else:
        new_qty = existing["quantity"] + 1
        cursor.execute(
            "UPDATE cart SET quantity = ? WHERE id = ?",
            (new_qty, existing["id"]),
        )
        conn.commit()
        conn.close()
        return "increased", new_qty


# --------------------------------------------
# گرفتن سبد
# --------------------------------------------
def get_cart(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT cart.id, cart.product_id, cart.quantity,
               products.name, products.price
        FROM cart
        JOIN products ON cart.product_id = products.id
        WHERE cart.user_id = ?
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


# --------------------------------------------
# حذف یکی یکی از سبد
# --------------------------------------------
def remove_from_cart(cart_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT quantity FROM cart WHERE id = ?", (cart_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return "not_found", 0

    qty = row["quantity"]
    if qty > 1:
        new_qty = qty - 1
        cursor.execute("UPDATE cart SET quantity = ? WHERE id = ?", (new_qty, cart_id))
        conn.commit()
        conn.close()
        return "decreased", new_qty
    else:
        cursor.execute("DELETE FROM cart WHERE id = ?", (cart_id,))
        conn.commit()
        conn.close()
        return "removed", 0


# --------------------------------------------
# خالی کردن سبد
# --------------------------------------------
def clear_cart(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM cart WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()


# --------------------------------------------
# ثبت سفارش
# --------------------------------------------
def create_order(user_id):
    cart_items = get_cart(user_id)
    if not cart_items:
        return None

    total = sum(item["price"] * item["quantity"] for item in cart_items)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO orders (user_id, total_price) VALUES (?, ?)",
        (user_id, total),
    )
    order_id = cursor.lastrowid

    for item in cart_items:
        cursor.execute(
            "INSERT INTO order_items (order_id, product_id, price, quantity) "
            "VALUES (?, ?, ?, ?)",
            (order_id, item["product_id"], item["price"], item["quantity"]),
        )

    conn.commit()
    conn.close()
    clear_cart(user_id)
    return order_id, total


# --------------------------------------------
# پرداخت‌ها
# --------------------------------------------
def create_payment(order_id, user_id, amount, method, authority=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO payments (order_id, user_id, amount, method, authority) "
        "VALUES (?, ?, ?, ?, ?)",
        (order_id, user_id, amount, method, authority),
    )
    conn.commit()
    payment_id = cursor.lastrowid
    conn.close()
    return payment_id


def get_payment_by_authority(authority):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM payments WHERE authority = ?", (authority,))
    row = cursor.fetchone()
    conn.close()
    return row


def complete_payment(authority, ref_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE payments SET status = 'paid', ref_id = ? WHERE authority = ?",
        (ref_id, authority),
    )
    cursor.execute("SELECT order_id FROM payments WHERE authority = ?", (authority,))
    order_id = cursor.fetchone()["order_id"]
    cursor.execute(
        "UPDATE orders SET status = 'confirmed' WHERE id = ?", (order_id,)
    )
    conn.commit()
    conn.close()
    return order_id


# --------------------------------------------
# سفارش‌ها
# --------------------------------------------
def get_order(order_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    row = cursor.fetchone()
    conn.close()
    return row


def set_order_address(order_id, address):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE orders SET address = ? WHERE id = ?", (address, order_id)
    )
    conn.commit()
    conn.close()


def set_order_status(order_id, status):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE orders SET status = ? WHERE id = ?", (status, order_id)
    )
    conn.commit()
    conn.close()


def get_confirmed_orders():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM orders WHERE status = 'confirmed' ORDER BY id DESC"
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_order_items(order_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT oi.*, p.name
        FROM order_items oi
        JOIN products p ON oi.product_id = p.id
        WHERE oi.order_id = ?
    """, (order_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows