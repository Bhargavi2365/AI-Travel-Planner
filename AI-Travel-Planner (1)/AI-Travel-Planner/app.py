"""
app.py
------
Main Flask application for the AI Travel Planner.

Routes
------
GET  /                -> home page (input form)
POST /generate         -> runs the AI agent and shows the itinerary
GET  /register         -> optional signup form
POST /register         -> create account
GET  /login            -> optional login form
POST /login            -> authenticate
GET  /logout           -> clear session
GET  /history          -> list of previously generated plans (login required)
GET  /plan/<id>         -> re-view a saved plan
"""

import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

import database
import ai
import weather

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key-change-me")

database.init_db()

INTEREST_OPTIONS = ["Adventure", "Beaches", "Historical places", "Food", "Shopping", "Nature"]


@app.context_processor
def inject_globals():
    return {"current_user": session.get("username"), "interest_options": INTEREST_OPTIONS}


# --------------------------------------------------------------------- home
@app.route("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------- generate
@app.route("/generate", methods=["POST"])
def generate():
    destination = request.form.get("destination", "").strip()
    days = request.form.get("days", "3").strip()
    budget = request.form.get("budget", "0").strip()
    interests = request.form.getlist("interests")

    # basic server-side validation - never trust the client
    errors = []
    if not destination:
        errors.append("Destination is required.")
    try:
        days_int = int(days)
        if days_int < 1 or days_int > 30:
            errors.append("Days must be between 1 and 30.")
    except ValueError:
        errors.append("Days must be a whole number.")
        days_int = 3
    try:
        budget_val = float(budget)
        if budget_val <= 0:
            errors.append("Budget must be a positive number.")
    except ValueError:
        errors.append("Budget must be a number.")
        budget_val = 0
    if not interests:
        errors.append("Select at least one interest.")

    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("index"))

    itinerary = ai.generate_itinerary(destination, days_int, budget_val, interests)
    weather_info = weather.get_weather(destination)

    user_id = session.get("user_id")
    plan_id = database.save_plan(user_id, destination, days_int, budget_val, interests, itinerary)

    return render_template(
        "result.html",
        itinerary=itinerary,
        weather=weather_info,
        plan_id=plan_id,
        destination=destination,
        budget=budget_val,
        days=days_int,
    )


@app.route("/plan/<int:plan_id>")
def view_plan(plan_id):
    row = database.get_plan(plan_id)
    if row is None:
        flash("Plan not found.", "error")
        return redirect(url_for("index"))

    import json
    itinerary = json.loads(row["itinerary_json"])
    weather_info = weather.get_weather(row["destination"])

    return render_template(
        "result.html",
        itinerary=itinerary,
        weather=weather_info,
        plan_id=row["id"],
        destination=row["destination"],
        budget=row["budget"],
        days=row["days"],
    )


# ------------------------------------------------------------- auth (opt.)
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username and password are required.", "error")
            return redirect(url_for("register"))

        ok = database.create_user(username, generate_password_hash(password))
        if not ok:
            flash("That username is already taken.", "error")
            return redirect(url_for("register"))

        flash("Account created. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("login.html", mode="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = database.get_user_by_username(username)
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid username or password.", "error")
            return redirect(url_for("login"))

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        flash(f"Welcome back, {user['username']}!", "success")
        return redirect(url_for("index"))

    return render_template("login.html", mode="login")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("index"))


@app.route("/history")
def history():
    if not session.get("user_id"):
        flash("Please log in to view your saved plans.", "error")
        return redirect(url_for("login"))
    plans = database.get_plans_for_user(session["user_id"])
    return render_template("history.html", plans=plans)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
