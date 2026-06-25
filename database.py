import sqlite3
from contextlib import contextmanager

from config import DATABASE_PATH
from encryption import decrypt, encrypt


@contextmanager
def _conn():
    conn = sqlite3.connect(DATABASE_PATH)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                telegram_id INTEGER PRIMARY KEY,
                api_key_enc TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def save_api_key(telegram_id: int, api_key: str) -> None:
    enc = encrypt(api_key)
    with _conn() as conn:
        conn.execute(
            """
            INSERT INTO users (telegram_id, api_key_enc)
            VALUES (?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET api_key_enc = excluded.api_key_enc
            """,
            (telegram_id, enc),
        )


def get_api_key(telegram_id: int) -> str | None:
    with _conn() as conn:
        row = conn.execute(
            "SELECT api_key_enc FROM users WHERE telegram_id = ?",
            (telegram_id,),
        ).fetchone()
    if not row:
        return None
    return decrypt(row[0])


def has_api_key(telegram_id: int) -> bool:
    return get_api_key(telegram_id) is not None
