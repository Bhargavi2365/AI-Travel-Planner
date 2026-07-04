"""
database.py
-----------
Very small SQLite data-access layer for the AI Travel Planner.

Tables
------
users : id, username, password_hash, created_at
plans : id, user_id (nullable), destination, days, budget,
        interests, itinerary_json, created_at

Keeping this in its own module (instead of stuffing raw SQL into
app.py) is good practice for a college project: it shows separation
of concerns and makes the code easy to grade / extend.
"""

import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they do not already exist. Safe to call every startup."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            destination TEXT NOT NULL,
            days INTEGER NOT NULL,
            budget REAL NOT NULL,
            interests TEXT NOT NULL,
            itinerary_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
        """
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------- users ----
def create_user(username: str, password_hash: str):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, password_hash, datetime.utcnow().isoformat()),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False  # username already taken
    finally:
        conn.close()


def get_user_by_username(username: str):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return row


def get_user_by_id(user_id: int):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return row


# ---------------------------------------------------------------- plans ----
def save_plan(user_id, destination, days, budget, interests, itinerary: dict):
    conn = get_connection()
    conn.execute(
        """INSERT INTO plans
           (user_id, destination, days, budget, interests, itinerary_json, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            user_id,
            destination,
            days,
            budget,
            ", ".join(interests) if isinstance(interests, list) else interests,
            json.dumps(itinerary),
            datetime.utcnow().isoformat(),
        ),
    )
    conn.commit()
    plan_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()
    return plan_id


def get_plan(plan_id: int):
    conn = get_connection()
    row = conn.execute("SELECT * FROM plans WHERE id = ?", (plan_id,)).fetchone()
    conn.close()
    return row


def get_plans_for_user(user_id: int):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM plans WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
    ).fetchall()
    conn.close()
    return rows
