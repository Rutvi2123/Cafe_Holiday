# SM VITA CDAC Canteen Management System

A Flask + SQLite web application for the SM VITA CDAC campus canteen. Students and staff can browse the menu, add food to a cart, place an order, and view their order history. Admin users can manage menu items and monitor orders.

## Campus menu layout

The customer menu is arranged into separate counters:

- **Breakfast** – poha, upma, idli sambar and masala dosa.
- **Meals & Thalis** – Maharashtrian-style mini, regular and special thalis, varan bhaat, pithla bhakri, masale bhaat, dal khichdi, rajma rice, chole rice, roti sabzi and veg pulao.
- **Snacks** – vada pav, samosa, sandwiches, fries, garlic bread, pav bhaji, burger, Maggi and pasta.
- **Beverages** – chai, coffee, cold coffee, lemonade, lime soda and buttermilk.
- **Desserts** – gulab jamun and brownie.

The menu page has separate visual panels for **Meals & Thalis** and **Snacks**. Search and category filters remain available.

## Technology stack

- **Frontend:** HTML, CSS, Jinja templates, vanilla JavaScript
- **Backend:** Python, Flask
- **Database:** SQLite
- **Authentication:** Flask sessions and password hashing
- **Security:** CSRF protection
- **Food images:** dish-specific Unsplash image URLs; admin-provided image URLs are supported

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Set `CAFE_ADMIN_USER` and `CAFE_ADMIN_PASSWORD` in your terminal before the first run, or run `python setup_admin.py` to create/reset your local administrator login interactively.
4. Run `python app.py`.
5. Open the local URL printed by Flask in your browser.

The SQLite database is created in the application's instance folder on first run. Menu prices are sample INR values and should be confirmed by the canteen before real use.

## Image note

The garlic bread mapping has been replaced with a verified garlic-bread photograph. The vada pav, samosa, pav bhaji and thali mappings also point to food-specific Unsplash photographs. The old incorrect garlic-bread photo ID is explicitly ignored if it remains in an older database row.


## Admin login

- Login page: `http://127.0.0.1:5000/login`
- Admin dashboard: `http://127.0.0.1:5000/admin`
- Username/password: the values you set in `CAFE_ADMIN_USER` and `CAFE_ADMIN_PASSWORD`. This project intentionally does not ship with a hard-coded admin password. If an admin already exists in your SQLite database, changing environment variables alone will not reset that existing account; run `python setup_admin.py` to reset the chosen username.
