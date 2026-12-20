"""Create or reset a local canteen administrator account."""
import getpass

from app import create_app
from database.db import get_db, create_user, hash_password
import secrets

app = create_app()
with app.app_context():
    username = input("Admin username: ").strip()
    password = getpass.getpass("Admin password (minimum 8 characters): ")
    confirm = getpass.getpass("Confirm password: ")
    if len(username) < 3 or len(username) > 50:
        raise SystemExit("Username must be 3 to 50 characters.")
    if len(password) < 8:
        raise SystemExit("Password must contain at least 8 characters.")
    if password != confirm:
        raise SystemExit("Passwords do not match.")

    db = get_db()
    existing = db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
    salt = secrets.token_bytes(16)
    pw_hash = hash_password(password, salt)
    if existing:
        db.execute(
            "UPDATE users SET salt=?, pw_hash=?, role='admin', user_type='admin' WHERE id=?",
            (salt, pw_hash, existing["id"]),
        )
        print(f"Updated administrator account: {username}")
    else:
        create_user(db, username, password, role="admin")
        print(f"Created administrator account: {username}")
    db.commit()
    print("Login at http://127.0.0.1:5000/login, then open http://127.0.0.1:5000/admin")
