import sqlite3
import hashlib
import os
from datetime import datetime
from typing import Optional

import bcrypt

from config import DB_PATH, DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Create tables and default admin user."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            is_active INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS conversion_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            original_filename TEXT NOT NULL,
            detected_type TEXT NOT NULL,
            output_filename TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            pages_count INTEGER DEFAULT 0,
            tables_count INTEGER DEFAULT 0,
            error_message TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            completed_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
    """)

    # Create default admin if not exists
    existing = cursor.execute(
        "SELECT id FROM users WHERE username = ?", (DEFAULT_ADMIN_USERNAME,)
    ).fetchone()

    if not existing:
        pw_hash = bcrypt.hashpw(
            DEFAULT_ADMIN_PASSWORD.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")
        cursor.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (DEFAULT_ADMIN_USERNAME, pw_hash, "admin"),
        )

    conn.commit()
    conn.close()


def verify_user(username: str, password: str) -> Optional[dict]:
    """Verify credentials. Returns user dict or None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ? AND is_active = 1", (username,)
    ).fetchone()
    conn.close()

    if row and bcrypt.checkpw(password.encode("utf-8"), row["password_hash"].encode("utf-8")):
        return dict(row)
    return None


def create_user(username: str, password: str, role: str = "user") -> tuple[bool, str]:
    """Create a new user. Returns (success, message)."""
    conn = get_connection()
    try:
        pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, pw_hash, role),
        )
        conn.commit()
        return True, "회원가입 성공"
    except sqlite3.IntegrityError:
        return False, "이미 존재하는 사용자명입니다"
    finally:
        conn.close()


def get_all_users() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, username, role, created_at, is_active FROM users ORDER BY id"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_user_role(user_id: int, new_role: str):
    conn = get_connection()
    conn.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
    conn.commit()
    conn.close()


def toggle_user_active(user_id: int):
    conn = get_connection()
    conn.execute(
        "UPDATE users SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END WHERE id = ?",
        (user_id,),
    )
    conn.commit()
    conn.close()


def delete_user(user_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()


def log_conversion(
    user_id: int,
    original_filename: str,
    detected_type: str,
    status: str = "pending",
    output_filename: str = None,
    pages_count: int = 0,
    tables_count: int = 0,
    error_message: str = None,
) -> int:
    conn = get_connection()
    cursor = conn.execute(
        """INSERT INTO conversion_logs
           (user_id, original_filename, detected_type, status, output_filename,
            pages_count, tables_count, error_message)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, original_filename, detected_type, status, output_filename,
         pages_count, tables_count, error_message),
    )
    log_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return log_id


def update_conversion_log(log_id: int, **kwargs):
    conn = get_connection()
    sets = []
    vals = []
    for k, v in kwargs.items():
        sets.append(f"{k} = ?")
        vals.append(v)
    vals.append(log_id)
    conn.execute(f"UPDATE conversion_logs SET {', '.join(sets)} WHERE id = ?", vals)
    conn.commit()
    conn.close()


def get_user_logs(user_id: int) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM conversion_logs WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_logs() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        """SELECT cl.*, u.username
           FROM conversion_logs cl
           JOIN users u ON cl.user_id = u.id
           ORDER BY cl.created_at DESC"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_stats() -> dict:
    conn = get_connection()
    total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_conversions = conn.execute("SELECT COUNT(*) FROM conversion_logs").fetchone()[0]
    successful = conn.execute(
        "SELECT COUNT(*) FROM conversion_logs WHERE status = 'success'"
    ).fetchone()[0]
    failed = conn.execute(
        "SELECT COUNT(*) FROM conversion_logs WHERE status = 'error'"
    ).fetchone()[0]
    conn.close()
    return {
        "total_users": total_users,
        "total_conversions": total_conversions,
        "successful": successful,
        "failed": failed,
    }
