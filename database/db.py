import hashlib
import hmac
import os
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import current_app, g

DEFAULT_MENU = [
    # Breakfast and quick morning meals (sample INR prices; editable by admin).
    ("Poha", "Breakfast", 35, "Light flattened rice with onion, peanuts and lemon."),
    ("Upma", "Breakfast", 40, "Warm semolina breakfast with vegetables."),
    ("Idli Sambar", "Breakfast", 50, "Steamed idlis served with sambar and chutney."),
    ("Masala Dosa", "Breakfast", 70, "Crispy dosa filled with spiced potato masala."),
    ("Vada Pav", "Snacks", 25, "Mumbai-style potato fritter in a pav."),
    ("Samosa", "Snacks", 20, "Crisp pastry filled with spiced potato."),
    # Meals and thalis.
    ("Mini Veg Thali", "Meals & Thalis", 90, "2 chapatis, one seasonal Maharashtrian bhaji, varan (toor dal), steamed rice, koshimbir, pickle and papad."),
    ("Regular Veg Thali", "Meals & Thalis", 120, "2 chapatis, two seasonal bhajis, varan or aamti, steamed rice, koshimbir, pickle and papad."),
    ("Special Veg Thali", "Meals & Thalis", 150, "3 chapatis or bhakri, two bhajis, dal, steamed rice, koshimbir, papad, pickle and a small sweet."),
    ("Varan Bhaat", "Meals & Thalis", 70, "Simple Maharashtrian comfort meal of toor dal (varan), steamed rice, ghee and lemon pickle."),
    ("Rajma Rice", "Meals & Thalis", 85, "Punjabi rajma cooked in an onion-tomato masala, served with steamed rice."),
    ("Chole Rice", "Meals & Thalis", 85, "Punjabi chole (spiced chickpea curry) served with steamed rice and onion."),
    ("Roti Sabzi", "Meals & Thalis", 75, "Soft chapatis served with a homestyle seasonal Indian vegetable bhaji."),
    ("Veg Pulao", "Meals & Thalis", 80, "Basmati rice cooked with mixed vegetables and whole spices, served with raita."),
    ("Pithla Bhakri", "Meals & Thalis", 85, "Traditional Maharashtrian besan pithla served with jowar bhakri, onion and thecha."),
    ("Masale Bhaat", "Meals & Thalis", 85, "Maharashtrian one-pot rice cooked with vegetables, goda masala and peanuts, served with curd."),
    ("Dal Khichdi", "Meals & Thalis", 80, "Soft one-pot rice and moong dal khichdi tempered with cumin, ghee and mild spices."),
    # Snacks and fast food.
    ("Veg Sandwich", "Snacks", 50, "Fresh vegetables layered between toasted bread."),
    ("Grilled Cheese Sandwich", "Snacks", 70, "Golden toast with melted cheese."),
    ("French Fries", "Snacks", 60, "Crispy, golden potato fries."),
    ("Garlic Bread", "Snacks", 70, "Toasted bread with garlic butter and herbs."),
    ("Pav Bhaji", "Snacks", 80, "Mumbai-style spiced vegetable mash with buttered pav."),
    ("Veg Burger", "Snacks", 70, "Vegetable patty burger with fresh toppings."),
    ("Masala Maggi", "Snacks", 45, "Instant noodles tossed with vegetables and masala."),
    ("White Sauce Pasta", "Snacks", 100, "Creamy pasta with herbs and vegetables."),
    # Hot and cold beverages.
    ("Masala Chai", "Beverages", 15, "Indian tea brewed with warming spices."),
    ("Coffee", "Beverages", 20, "Freshly prepared hot coffee."),
    ("Cold Coffee", "Beverages", 50, "Chilled coffee blended until creamy."),
    ("Lemonade", "Beverages", 25, "Fresh, bright and citrusy."),
    ("Fresh Lime Soda", "Beverages", 30, "Refreshing lime soda, sweet or salted."),
    ("Buttermilk", "Beverages", 20, "Cool, lightly spiced Indian buttermilk."),
    # Desserts.
    ("Gulab Jamun", "Desserts", 30, "Soft milk-solid dumplings in sugar syrup."),
    ("Brownie", "Desserts", 50, "A fudgy chocolate brownie."),
]


def get_db():
    if "db" not in g:
        db_path = current_app.config["DATABASE"]
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def _columns(db, table):
    return {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}


def init_db(app):
    with app.app_context():
        db = get_db()
        schema = Path(app.root_path, "database", "schema.sql").read_text(encoding="utf-8")
        db.executescript(schema)

        # Small, additive migrations so an existing Cafe Holiday SQLite database can be reused.
        if "status" not in _columns(db, "orders"):
            db.execute("ALTER TABLE orders ADD COLUMN status TEXT NOT NULL DEFAULT 'Received'")
        if "description" not in _columns(db, "menu"):
            db.execute("ALTER TABLE menu ADD COLUMN description TEXT NOT NULL DEFAULT ''")
        if "image" not in _columns(db, "menu"):
            db.execute("ALTER TABLE menu ADD COLUMN image TEXT NOT NULL DEFAULT ''")
        if "note" not in _columns(db, "order_items"):
            db.execute("ALTER TABLE order_items ADD COLUMN note TEXT NOT NULL DEFAULT ''")
        if "image_url" not in _columns(db, "order_items"):
            db.execute("ALTER TABLE order_items ADD COLUMN image_url TEXT NOT NULL DEFAULT ''")
        if "created_at" not in _columns(db, "users"):
            db.execute("ALTER TABLE users ADD COLUMN created_at TEXT NOT NULL DEFAULT ''")
        if "user_type" not in _columns(db, "users"):
            db.execute("ALTER TABLE users ADD COLUMN user_type TEXT NOT NULL DEFAULT 'student'")

        # Keep Indian meal descriptions accurate on existing databases too.
        meal_descriptions = {
            "mini veg thali": "2 chapatis, one seasonal Maharashtrian bhaji, varan (toor dal), steamed rice, koshimbir, pickle and papad.",
            "regular veg thali": "2 chapatis, two seasonal bhajis, varan or aamti, steamed rice, koshimbir, pickle and papad.",
            "special veg thali": "3 chapatis or bhakri, two bhajis, dal, steamed rice, koshimbir, papad, pickle and a small sweet.",
            "varan bhaat": "Simple Maharashtrian comfort meal of toor dal (varan), steamed rice, ghee and lemon pickle.",
            "rajma rice": "Punjabi rajma cooked in an onion-tomato masala, served with steamed rice.",
            "chole rice": "Punjabi chole (spiced chickpea curry) served with steamed rice and onion.",
            "roti sabzi": "Soft chapatis served with a homestyle seasonal Indian vegetable bhaji.",
            "veg pulao": "Basmati rice cooked with mixed vegetables and whole spices, served with raita.",
        }
        for item_name, description in meal_descriptions.items():
            db.execute("UPDATE menu SET description=? WHERE lower(name)=?", (description, item_name))

        # Rename the older generic Dal Rice item to its Maharashtrian menu name.
        if db.execute("SELECT 1 FROM menu WHERE lower(name)='varan bhaat'").fetchone() is None:
            db.execute("UPDATE menu SET name='Varan Bhaat' WHERE lower(name)='dal rice'")
        # Keep Mumbai street-food items in the quick-bites counter on existing databases too.
        db.execute("UPDATE menu SET category='Snacks' WHERE lower(name)='vada pav'")

        # Seed the campus menu on first run and add missing canteen dishes to
        # an existing Cafe Holiday database without overwriting edited prices.
        db.executemany(
            "INSERT OR IGNORE INTO menu(name, category, price, description) VALUES (?, ?, ?, ?)",
            DEFAULT_MENU,
        )
        # Reclassify legacy cafe categories while preserving existing item prices.
        db.execute("UPDATE menu SET category='Beverages' WHERE category IN ('Coffee', 'Tea', 'Cold Drinks')")

        # Admin is created only when credentials are explicitly configured.
        admin_user = os.getenv("CAFE_ADMIN_USER")
        admin_password = os.getenv("CAFE_ADMIN_PASSWORD")
        if admin_user and admin_password and not db.execute(
            "SELECT 1 FROM users WHERE role='admin' LIMIT 1"
        ).fetchone():
            create_user(db, admin_user.strip(), admin_password, role="admin")
        db.commit()


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)


def create_user(db, username, password, role="customer", user_type="student"):
    salt = secrets.token_bytes(16)
    if role == "admin":
        user_type = "admin"
    db.execute(
        "INSERT INTO users(username, salt, pw_hash, role, user_type) VALUES (?, ?, ?, ?, ?)",
        (username, salt, hash_password(password, salt), role, user_type),
    )


def authenticate(username, password):
    row = get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    if row and hmac.compare_digest(bytes(row["pw_hash"]), hash_password(password, bytes(row["salt"]))):
        return dict(row)
    return None


def register_customer(username, password, user_type="student"):
    if user_type not in {"student", "staff"}:
        raise ValueError("User type must be student or staff.")
    db = get_db()
    try:
        create_user(db, username, password, role="customer", user_type=user_type)
        db.commit()
        return True
    except sqlite3.IntegrityError:
        db.rollback()
        return False


def list_categories():
    return [r[0] for r in get_db().execute("SELECT DISTINCT category FROM menu ORDER BY category")]


def list_menu(search="", category="All", available_only=True):
    sql = "SELECT * FROM menu WHERE name LIKE ?"
    args = [f"%{search}%"]
    if category != "All":
        sql += " AND category = ?"
        args.append(category)
    if available_only:
        sql += " AND available = 1"
    return get_db().execute(sql + " ORDER BY category, name", args).fetchall()


def get_menu_item(item_id):
    return get_db().execute("SELECT * FROM menu WHERE id = ?", (item_id,)).fetchone()


def save_menu_item(name, category, price, available, description="", item_id=None, image=""):
    db = get_db()
    if item_id:
        db.execute(
            "UPDATE menu SET name=?, category=?, price=?, available=?, description=?, image=? WHERE id=?",
            (name, category, price, available, description, image, item_id),
        )
    else:
        db.execute(
            "INSERT INTO menu(name, category, price, available, description, image) VALUES (?, ?, ?, ?, ?, ?)",
            (name, category, price, available, description, image),
        )
    db.commit()


def delete_menu_item(item_id):
    db = get_db()
    db.execute("DELETE FROM menu WHERE id = ?", (item_id,))
    db.commit()


def place_order(user_id, cart, gst_rate, image_map=None):
    """Create an order atomically. cart is {menu_id: {quantity, note}}."""
    db = get_db()
    try:
        subtotal = 0.0
        lines = []
        for item_id, details in cart.items():
            item = get_menu_item(int(item_id))
            quantity = int(details.get("quantity", 0))
            if not item or not item["available"] or quantity < 1 or quantity > 50:
                raise ValueError("One or more cart items are no longer available.")
            subtotal += float(item["price"]) * quantity
            image_url = (image_map or {}).get(str(item_id), "")
            lines.append((item["name"], float(item["price"]), quantity, details.get("note", "")[:250], image_url))
        if not lines:
            raise ValueError("Your cart is empty.")
        total = round(subtotal * (1 + gst_rate), 2)
        cursor = db.execute(
            "INSERT INTO orders(user_id, total, created_at) VALUES (?, ?, ?)",
            (user_id, total, datetime.now().strftime("%Y-%m-%d %H:%M")),
        )
        order_id = cursor.lastrowid
        db.executemany(
            "INSERT INTO order_items(order_id, item_name, unit_price, quantity, note, image_url) VALUES (?, ?, ?, ?, ?, ?)",
            [(order_id, *line) for line in lines],
        )
        db.commit()
        return order_id, round(subtotal, 2), round(subtotal * gst_rate, 2), total
    except Exception:
        db.rollback()
        raise


def list_orders(user_id=None):
    sql = "SELECT o.*, u.username FROM orders o JOIN users u ON u.id=o.user_id"
    args = ()
    if user_id is not None:
        sql += " WHERE o.user_id = ?"
        args = (user_id,)
    return get_db().execute(sql + " ORDER BY o.id DESC", args).fetchall()


def get_order(order_id):
    db = get_db()
    order = db.execute(
        "SELECT o.*, u.username FROM orders o JOIN users u ON u.id=o.user_id WHERE o.id=?",
        (order_id,),
    ).fetchone()
    if not order:
        return None, []
    items = db.execute(
        "SELECT item_name, unit_price, quantity, note, image_url FROM order_items WHERE order_id=? ORDER BY id",
        (order_id,),
    ).fetchall()
    return order, items


def update_order_status(order_id, status):
    get_db().execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
    get_db().commit()


def dashboard_metrics():
    db = get_db()
    today = datetime.now().strftime("%Y-%m-%d")
    revenue = db.execute("SELECT COALESCE(SUM(total), 0) FROM orders WHERE substr(created_at,1,10)=?", (today,)).fetchone()[0]
    order_count = db.execute("SELECT COUNT(*) FROM orders WHERE substr(created_at,1,10)=?", (today,)).fetchone()[0]
    customers = db.execute("SELECT COUNT(*) FROM users WHERE role='customer'").fetchone()[0]
    popular = db.execute(
        "SELECT item_name, SUM(quantity) AS qty FROM order_items GROUP BY item_name ORDER BY qty DESC LIMIT 5"
    ).fetchall()
    return {"today_revenue": revenue, "today_orders": order_count, "customers": customers, "popular": popular}
