from functools import wraps
from flask import flash, redirect, session, url_for


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user"):
            flash("Please log in to continue.", "info")
            return redirect(url_for("login", next=request_path()))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = session.get("user")
        if not user:
            flash("Please log in first.", "info")
            return redirect(url_for("login"))
        if user.get("role") != "admin":
            flash("You do not have permission to view that page.", "error")
            return redirect(url_for("home"))
        return view(*args, **kwargs)
    return wrapped


def request_path():
    from flask import request
    return request.full_path if request.query_string else request.path
