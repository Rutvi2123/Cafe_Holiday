import os
import sqlite3
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect

from config import Config
from database.db import (
    authenticate, close_db, dashboard_metrics, delete_menu_item, get_menu_item,
    get_order, init_db, list_categories, list_menu, list_orders, place_order,
    register_customer, save_menu_item, update_order_status,
)
from services.auth import admin_required, login_required


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    CSRFProtect(app)
    if test_config:
        app.config.update(test_config)
    app.teardown_appcontext(close_db)
    init_db(app)

    def current_user():
        return session.get("user")

    @app.context_processor
    def inject_globals():
        return {"current_user": current_user(), "currency": app.config["CURRENCY"]}

    @app.get("/")
    def home():
        featured = [dict(item) for item in list_menu(available_only=True)[:6]]
        for item in featured:
            item["display_image"] = menu_image(item)
        return render_template("home.html", featured=featured)

    def menu_image(item):
        """Return a dish-specific image, falling back to a category image."""
        name = item["name"].lower()
        saved_image = (item["image"] or "").strip()
        # Ignore the previously incorrect garlic-bread photo if it exists in an
        # older local database; the verified dish photo below is used instead.
        # These dish-specific assets always win over stale URLs stored in older DBs.
        fixed_food_images = {
            "poha": "https://commons.wikimedia.org/wiki/Special:FilePath/Indian_Breakfast_Poha.jpg?width=900",
            "buttermilk": "https://commons.wikimedia.org/wiki/Special:FilePath/Buttermilk_glass.jpg?width=900",
            "fresh lime soda": "https://commons.wikimedia.org/wiki/Special:FilePath/Fresh_Lime.JPG?width=900",
            "gulab jamun": "https://commons.wikimedia.org/wiki/Special:FilePath/Gulabjamun.jpg?width=900",
            # Indian meals: each item has its own dish-matched image URL.
            "mini veg thali": "https://media-assets.swiggy.com/swiggy/image/upload/fl_lossy%2Cf_auto%2Cq_auto/FOOD_CATALOG/IMAGES/CMS/2026/1/4/7512da94-310a-43b1-b6bb-4f6018d0f8ca_bafcbe92-c03b-40e2-ac1e-48506b53b372.jpg",
            "regular veg thali": "https://media-assets.swiggy.com/swiggy/image/upload/fl_lossy%2Cf_auto%2Cq_auto%2Cw_400/bd66f2a23f18e44d1ee3171a98f2f959",
            "special veg thali": "https://b.zmtcdn.com/data/dish_photos/0cd/3f972e866d5ca5be60f72f8b1c6040cd.png",
            "varan bhaat": "https://commons.wikimedia.org/wiki/Special:FilePath/Varan_Bhat.jpg?width=900",
            "rajma rice": "https://www.gomill.in/menu/Rajma%20Chawal.png",
            "chole rice": "https://www.jewelofasia.com.au/cdn/shop/files/Panjabi-Chole-with-Basmati-Rice.jpg?v=1753416611&width=1200",
            "roti sabzi": "https://dukaan.b-cdn.net/700x700/webp/221791/1c9a7d9e-490f-43c9-9c2e-9dd68cf8ac88.png",
            "veg pulao": "https://teresasrecipes.com/images/0c2c7efe-9b0c-4ebf-be09-56f604e6dc6b.jpg",
            "masale bhaat": "https://kitchenmai.com/wp-content/uploads/2020/05/masale_bhaat_blog-e1589470474679-500x500.jpg",
            "pithla bhakri": "https://restaurantindia.s3.ap-south-1.amazonaws.com/s3fs-public/inline-images/pithla%20bhakri.jpg",
            "dal khichdi": "https://ravidfoods.com/images/clients/DalKhichdi-readytoeat-pdt1.webp",
        }
        if name in fixed_food_images:
            return fixed_food_images[name]
        images = {
            # Existing cafe favourites.
            "espresso": "photo-1510591509098-f4fdc6d0ff04",
            "americano": "photo-1497515114629-f71d768fd07c",
            "cappuccino": "photo-1570968915860-54d5c301fa9f",
            "latte": "photo-1461023058943-07fcbe16d735",
            "cold coffee": "photo-1517701604599-bb29b565090c",
            "masala chai": "photo-1544787219-7f47ccb76574",
            "green tea": "photo-1556679343-c7306c1976bc",
            "iced tea": "photo-1499638673689-79a0b5115d87",
            "veg sandwich": "photo-1528735602780-2552fd46c7af",
            "grilled cheese sandwich": "photo-1553909489-cd47e0ef937f",
            "french fries": "photo-1573080496219-bb080dd4f877",
            "garlic bread": "photo-1556008531-57e6eefc7be4",
            "pasta": "photo-1473093295043-cdd812d0e601",
            "white sauce pasta": "photo-1555949258-eb67b1ef0fff",
            "chocolate cake": "photo-1578985545062-69928b1d9587",
            "brownie": "photo-1606313564200-e75d5e30476c",
            "cheesecake": "photo-1533134242443-d4fd215305ad",
            "fresh juice": "photo-1600271886742-f049cd451bba",
            "lemonade": "photo-1513558161293-cdacff081e2d",
            "milkshake": "photo-1572490122747-3968b75cc699",
            # Indian canteen meals and snacks.
            "poha": "photo-1601050690117-94f5f6fa8bd7",
            "upma": "photo-1547592180-85f173990554",
            "idli sambar": "photo-1589301760014-d929f3979dbc",
            "masala dosa": "photo-1668236543090-82eba5ee5976",
            "vada pav": "photo-1750767397012-3413ba4fdbc7",
            "samosa": "photo-1772729996007-40bad08b3c40",
            "mini veg thali": "photo-1546833999-b9f581a1996d",
            "regular veg thali": "photo-1512058564366-18510be2db19",
            "special veg thali": "photo-1547592166-23ac45744acd",
            "dal rice": "photo-1546069901-ba9599a7e63c",
            "rajma rice": "photo-1555939594-58d7cb561ad1",
            "chole rice": "photo-1540189549336-e6e99c3679fe",
            "roti sabzi": "photo-1512621776951-a57141f2eefd",
            "veg pulao": "photo-1551024709-8f23befc6f87",
            "pav bhaji": "photo-1753357303396-704b5abe8945",
            "veg burger": "photo-1568901346375-23c9450c58cd",
            "masala maggi": "photo-1612929633738-8fe44f7ec841",
            "coffee": "photo-1495474472287-4d71bcdd2085",
            "fresh lime soda": "photo-1532634896-26909d0d4b47",
            "buttermilk": "photo-1576092768241-dec231879fc3",
            "gulab jamun": "photo-1666190092159-4d6f5b6a0d3b",
        }
        category_images = {
            "breakfast": "photo-1547592180-85f173990554",
            "meals & thalis": "photo-1546833999-b9f581a1996d",
            "snacks": "photo-1528735602780-2552fd46c7af",
            "beverages": "photo-1495474472287-4d71bcdd2085",
            "desserts": "photo-1578985545062-69928b1d9587",
            "coffee": "photo-1495474472287-4d71bcdd2085",
            "tea": "photo-1544787219-7f47ccb76574",
            "cold drinks": "photo-1600271886742-f049cd451bba",
        }
        if name in images:
            photo_id = images[name]
            return f"https://images.unsplash.com/{photo_id}?auto=format&fit=crop&w=900&q=85"
        # Preserve a custom image only for admin-created items without a built-in dish mapping.
        if saved_image and not (name == "garlic bread" and "photo-1573140247632-f8fd74997d5c" in saved_image):
            return saved_image
        photo_id = category_images.get(item["category"].lower(), "photo-1495474472287-4d71bcdd2085")
        return f"https://images.unsplash.com/{photo_id}?auto=format&fit=crop&w=900&q=85"

    @app.get("/menu")
    def menu():
        search = request.args.get("q", "").strip()[:80]
        category = request.args.get("category", "All")
        categories = list_categories()
        if category != "All" and category not in categories:
            category = "All"
        items = [dict(item) for item in list_menu(search, category)]
        for item in items:
            item["display_image"] = menu_image(item)
        # Keep the canteen menu visually organised into distinct food counters.
        menu_groups = [
            ("Breakfast", "Start your day", [x for x in items if x["category"].lower() == "breakfast"]),
            ("Meals & Thalis", "Maharashtrian thalis, homestyle sabzi, dal-rice and Indian comfort meals", [x for x in items if x["category"].lower() == "meals & thalis"]),
            ("Snacks", "Quick bites between sessions", [x for x in items if x["category"].lower() == "snacks"]),
            ("Beverages", "Chai, coffee and coolers", [x for x in items if x["category"].lower() == "beverages"]),
            ("Desserts", "Something sweet to finish", [x for x in items if x["category"].lower() == "desserts"]),
        ]
        menu_groups = [(name, subtitle, group_items) for name, subtitle, group_items in menu_groups if group_items]
        return render_template("menu.html", items=items, menu_groups=menu_groups, categories=categories,
                               selected_category=category, search=search)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user_type = request.form.get("user_type", "student")
            if len(username) < 3 or len(username) > 50 or len(password) < 8:
                flash("Use a username of 3–50 characters and a password of at least 8 characters.", "error")
            elif user_type not in {"student", "staff"}:
                flash("Please choose Student or Staff.", "error")
            elif register_customer(username, password, user_type):
                flash("Your account is ready. Please log in.", "success")
                return redirect(url_for("login"))
            else:
                flash("That username is already taken.", "error")
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            user = authenticate(request.form.get("username", "").strip(), request.form.get("password", ""))
            if user:
                session.clear()
                session["user"] = {"id": user["id"], "username": user["username"], "role": user["role"], "user_type": user.get("user_type", "student")}
                flash(f"Welcome back, {user['username']}!", "success")
                destination = request.args.get("next", "")
                if destination.startswith("/") and not destination.startswith("//"):
                    return redirect(destination)
                return redirect(url_for("admin_dashboard" if user["role"] == "admin" else "home"))
            flash("We couldn't match those login details. Please try again.", "error")
        return render_template("login.html")

    @app.post("/logout")
    def logout():
        session.clear()
        flash("You have been logged out. See you soon!", "success")
        return redirect(url_for("home"))

    @app.get("/cart")
    def cart():
        cart_data = session.get("cart", {})
        lines, subtotal = [], 0.0
        for item_id, details in cart_data.items():
            item = get_menu_item(item_id)
            if item and item["available"]:
                item = dict(item)
                item["display_image"] = menu_image(item)
                quantity = int(details.get("quantity", 1))
                line_total = float(item["price"]) * quantity
                subtotal += line_total
                lines.append({"item": item, "quantity": quantity, "note": details.get("note", ""), "line_total": line_total})
        gst = subtotal * app.config["GST_RATE"]
        return render_template("cart.html", lines=lines, subtotal=subtotal, gst=gst, total=subtotal + gst)

    @app.post("/cart/add/<int:item_id>")
    def add_to_cart(item_id):
        item = get_menu_item(item_id)
        if not item or not item["available"]:
            flash("That item is currently unavailable.", "error")
            return redirect(url_for("menu"))
        cart_data = session.get("cart", {})
        current = cart_data.get(str(item_id), {"quantity": 0, "note": ""})
        current["quantity"] = min(int(current.get("quantity", 0)) + 1, 50)
        cart_data[str(item_id)] = current
        session["cart"] = cart_data
        flash(f"✓ {item['name']} added to cart!", "success")
        safe_referrer = request.referrer if request.referrer and request.referrer.startswith("/") and not request.referrer.startswith("//") else url_for("menu")
        return redirect(safe_referrer)

    @app.post("/cart/update/<int:item_id>")
    def update_cart(item_id):
        cart_data = session.get("cart", {})
        key = str(item_id)
        if key in cart_data:
            try:
                quantity = int(request.form.get("quantity", "1"))
            except ValueError:
                quantity = 1
            if quantity <= 0:
                cart_data.pop(key)
            else:
                cart_data[key]["quantity"] = min(quantity, 50)
                cart_data[key]["note"] = request.form.get("note", "").strip()[:250]
            session["cart"] = cart_data
        return redirect(url_for("cart"))

    @app.post("/cart/remove/<int:item_id>")
    def remove_from_cart(item_id):
        cart_data = session.get("cart", {})
        cart_data.pop(str(item_id), None)
        session["cart"] = cart_data
        return redirect(url_for("cart"))

    @app.post("/checkout")
    def checkout():
        if not current_user():
            flash("Please log in before placing your order.", "info")
            return redirect(url_for("login", next=url_for("cart")))
        try:
            cart_snapshot = session.get("cart", {})
            image_map = {}
            for menu_id in cart_snapshot:
                menu_item = get_menu_item(menu_id)
                if menu_item:
                    image_map[str(menu_id)] = menu_image(menu_item)
            order_id, _subtotal, _gst, _total = place_order(
                current_user()["id"], cart_snapshot, app.config["GST_RATE"], image_map=image_map
            )
            session["cart"] = {}
            flash("Your order is in! We'll take good care of it.", "success")
            return redirect(url_for("receipt", order_id=order_id))
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("cart"))

    @app.get("/orders")
    @login_required
    def orders():
        user = current_user()
        return render_template("orders.html", orders=list_orders(None if user["role"] == "admin" else user["id"]))

    @app.get("/receipt/<int:order_id>")
    @login_required
    def receipt(order_id):
        order, items = get_order(order_id)
        if not order:
            abort(404)
        user = current_user()
        if user["role"] != "admin" and order["user_id"] != user["id"]:
            abort(403)
        items = [dict(row) for row in items]
        all_menu_items = [dict(m) for m in list_menu(available_only=False)]
        for row in items:
            # Always use the current dish-specific mapping so old placeholder or
            # incorrect image URLs do not survive on receipts.
            match = next((m for m in all_menu_items if m["name"].lower() == row["item_name"].lower()), None)
            if match:
                row["image_url"] = menu_image(match)
            elif not row.get("image_url"):
                row["image_url"] = url_for("static", filename="images/food-placeholder.svg")
        subtotal = sum(row["unit_price"] * row["quantity"] for row in items)
        return render_template("receipt.html", order=order, items=items, subtotal=subtotal,
                               gst=order["total"] - subtotal)

    @app.get("/admin")
    @admin_required
    def admin_dashboard():
        return render_template("admin/dashboard.html", metrics=dashboard_metrics(), orders=list_orders()[:8])

    @app.route("/admin/menu", methods=["GET", "POST"])
    @admin_required
    def admin_menu():
        if request.method == "POST":
            item_id = request.form.get("item_id") or None
            name = request.form.get("name", "").strip().title()
            category = request.form.get("category", "").strip().title()
            description = request.form.get("description", "").strip()[:250]
            image = request.form.get("image", "").strip()[:500]
            try:
                price = float(request.form.get("price", ""))
                if not name or not category or price < 0:
                    raise ValueError
                save_menu_item(name, category, price, 1 if request.form.get("available") == "on" else 0,
                               description, int(item_id) if item_id else None, image)
                flash("Menu item saved.", "success")
            except (ValueError, sqlite3.IntegrityError):
                flash("Please check the item details. Names must also be unique.", "error")
            return redirect(url_for("admin_menu"))
        admin_items = [dict(item) for item in list_menu(available_only=False)]
        for item in admin_items:
            item["display_image"] = menu_image(item)
        return render_template("admin/menu.html", items=admin_items)

    @app.post("/admin/menu/delete/<int:item_id>")
    @admin_required
    def admin_delete_menu_item(item_id):
        delete_menu_item(item_id)
        flash("Menu item deleted.", "success")
        return redirect(url_for("admin_menu"))

    @app.post("/admin/orders/<int:order_id>/status")
    @admin_required
    def admin_update_order_status(order_id):
        status = request.form.get("status", "Received")
        allowed = {"Received", "Preparing", "Ready for pickup", "Completed", "Cancelled"}
        if status in allowed:
            update_order_status(order_id, status)
            flash("Order status updated.", "success")
        else:
            flash("Invalid order status.", "error")
        return redirect(url_for("admin_dashboard"))

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", code=403, message="You don't have permission to view this page."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="We couldn't find that page."), 404

    return app


app = create_app()

if __name__ == "__main__":
    # Local development only. Use a production WSGI server when deployed.
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
