"""SQLite authentication and per-user calculation history (standard library only)."""
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime
from decimal import Decimal

from utils import parse_date, parse_decimal

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "compte_courant.db")
_PBKDF2_ITERATIONS = 120_000


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS calculations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                saved_at TEXT NOT NULL,
                title TEXT NOT NULL,
                params_json TEXT NOT NULL,
                operations_json TEXT NOT NULL,
                interest TEXT NOT NULL,
                commission TEXT NOT NULL,
                cpfd TEXT NOT NULL,
                total_agios TEXT NOT NULL,
                real_cost TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)


def _hash_password(password, salt_hex):
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        _PBKDF2_ITERATIONS,
    )
    return dk.hex()


def register_user(username, password):
    username = username.strip()
    if len(username) < 3:
        raise ValueError("Username must be at least 3 characters.")
    if len(password) < 4:
        raise ValueError("Password must be at least 4 characters.")

    salt = secrets.token_hex(16)
    pw_hash = _hash_password(password, salt)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with _connect() as conn:
            cur = conn.execute(
                "INSERT INTO users (username, password_hash, salt, created_at) VALUES (?, ?, ?, ?)",
                (username, pw_hash, salt, now),
            )
            return {"id": cur.lastrowid, "username": username}
    except sqlite3.IntegrityError:
        raise ValueError("That username is already taken.") from None


def authenticate_user(username, password):
    username = username.strip()
    if not username or not password:
        raise ValueError("Enter both username and password.")
    with _connect() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash, salt FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    if row is None:
        raise ValueError("Invalid username or password.")
    candidate = _hash_password(password, row["salt"])
    if not hmac.compare_digest(candidate, row["password_hash"]):
        raise ValueError("Invalid username or password.")
    return {"id": row["id"], "username": row["username"]}


def save_calculation(user_id, title, params_dict, operations_snapshot, result):
    """Store a completed calculation snapshot for the given user."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    serialized_ops = [
        {"label": op["label"], "amount": str(op["amount"]), "date_ope": str(op["date_ope"])}
        for op in operations_snapshot
    ]
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO calculations (
                user_id, saved_at, title, params_json, operations_json,
                interest, commission, cpfd, total_agios, real_cost
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                now,
                title or "Untitled session",
                json.dumps(params_dict, ensure_ascii=False),
                json.dumps(serialized_ops, ensure_ascii=False),
                str(result.interest),
                str(result.commission),
                str(result.cpfd),
                str(result.total_agios),
                str(result.real_cost),
            ),
        )
        return cur.lastrowid


def list_calculations(user_id):
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, saved_at, title, params_json, operations_json,
                   interest, commission, cpfd, total_agios, real_cost
            FROM calculations
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,),
        ).fetchall()
    items = []
    for row in rows:
        params = json.loads(row["params_json"])
        ops = json.loads(row["operations_json"])
        items.append({
            "id": row["id"],
            "saved_at": row["saved_at"],
            "title": row["title"],
            "close_date": params.get("close", ""),
            "op_count": len(ops),
            "interest": Decimal(row["interest"]),
            "commission": Decimal(row["commission"]),
            "cpfd": Decimal(row["cpfd"]),
            "total_agios": Decimal(row["total_agios"]),
            "real_cost": Decimal(row["real_cost"]),
        })
    return items


def get_calculation(calc_id, user_id):
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT id, saved_at, title, params_json, operations_json
            FROM calculations
            WHERE id = ? AND user_id = ?
            """,
            (calc_id, user_id),
        ).fetchone()
    if row is None:
        return None
    params = json.loads(row["params_json"])
    raw_ops = json.loads(row["operations_json"])
    operations = [
        {
            "label": op.get("label", ""),
            "amount": parse_decimal(str(op["amount"])),
            "date_ope": parse_date(str(op["date_ope"])),
        }
        for op in raw_ops
    ]
    return {"id": row["id"], "title": row["title"], "parameters": params, "operations": operations}


def delete_calculation(calc_id, user_id):
    with _connect() as conn:
        conn.execute("DELETE FROM calculations WHERE id = ? AND user_id = ?", (calc_id, user_id))