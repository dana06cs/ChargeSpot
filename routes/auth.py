from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from database import get_db_connection
from functools import wraps

auth = Blueprint("auth", __name__)

def get_active_user():
    user_id = session.get("user_id")

    if user_id is None:
        return None

    conn = get_db_connection()

    try:
        user = conn.execute(
            "SELECT * FROM Users WHERE userID = ? AND isActive = 1",
            (user_id,)
        ).fetchone()

        return user

    finally:
        conn.close()


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        user = get_active_user()

        if user is None:
            session.clear()
            flash("Please log in with an active account.", "error")
            return redirect(url_for("auth.login"))

        return view(*args, **kwargs)

    return wrapped_view


def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            user = get_active_user()

            if user is None:
                session.clear()
                flash("Please log in with an active account.", "error")
                return redirect(url_for("auth.login"))

            session["role"] = user["role"]

            if user["role"] != role:
                flash("You are not authorized to access this page.", "error")

                if user["role"] == "Administrator":
                    return redirect(url_for("admin_dashboard"))

                return redirect(url_for("driver_dashboard"))

            return view(*args, **kwargs)

        return wrapped_view

    return decorator

import sqlite3


@auth.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phoneNumber", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirmPassword", "")

        if not name or not email or not password:
            flash("Please fill in all required fields.", "error")
            return render_template("register.html")

        if "@" not in email:
            flash("Please enter a valid email.", "error")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return render_template("register.html")

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("register.html")

        conn = get_db_connection()

        try:
            conn.execute(
                """
                INSERT INTO Users
                (name, email, passwordHash, phoneNumber, role)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    name,
                    email,
                    generate_password_hash(password),
                    phone,
                    "Driver"
                )
            )

            conn.commit()
            flash("Account created successfully!", "success")

        except sqlite3.IntegrityError:
            conn.rollback()
            flash("Email is already registered.", "error")

        finally:
            conn.close()

    return render_template("register.html")
@auth.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()

        user = conn.execute(
            "SELECT * FROM Users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user is None:
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        if not user["isActive"]:
            flash("This account is disabled.", "error")
            return render_template("login.html")

        if not check_password_hash(user["passwordHash"], password):
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["userID"]
        session["name"] = user["name"]
        session["role"] = user["role"]

        flash("Logged in successfully!", "success")

        if user["role"] == "Administrator":
            return redirect(url_for("admin_dashboard"))

        return redirect(url_for("driver_dashboard"))

    return render_template("login.html")
@auth.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Logged out successfully!", "success")
    return redirect(url_for("auth.login"))