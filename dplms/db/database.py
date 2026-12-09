"""Thin PostgreSQL helper used by every screen.

Usage:
    rows = fetch_all("SELECT * FROM vw_license_details WHERE applicant_id = %s", (5,))
    one  = fetch_one("SELECT * FROM fn_authenticate(%s, %s)", (login, password))
    execute("CALL sp_withdraw_application(%s, %s)", (app_id, user_id))

Each call opens a connection, runs in ONE transaction (commit on success, rollback on error)
and closes it again. Errors are turned into DatabaseError with a message safe to show to users

"""
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor

from .config import DB_CONFIG


class DatabaseError(Exception):
    """Carries a friendly message for the UI."""


CONSTRAINT_MESSAGES = {
    "ux_users_email": "That email address is already in use.",
    "ck_users_email": "Please enter a valid email address.",
    "applicants_national_id_key": "That national ID is already registered.",
    "permit_types_code_key": "A permit type with that code already exists.",
    "permit_types_name_key": "A permit type with that name already exists.",
}


def _friendly(exc: Exception) -> str:
    diag = getattr(exc, "diag", None)
    message = getattr(diag, "message_primary", None)
    if message:
        for name, friendly in CONSTRAINT_MESSAGES.items():
            if name in message:
                return friendly
        return message
    lines = str(exc).strip().splitlines()
    return lines[0] if lines else "Unknown database error"


def connect():
    try:
        return psycopg2.connect(
            **DB_CONFIG,
            connect_timeout=5,
            options="-c search_path=dplms,public",
            cursor_factory=RealDictCursor,
        )
    except psycopg2.Error as exc:
        raise DatabaseError(
            "Cannot connect to the database.\n"
            "Check that PostgreSQL is running and that db/config.py is correct.\n\n" + _friendly(exc)
        ) from exc


def _run(sql: str, params, fetch: bool):
    conn = connect()
    try:
        with conn:                                   # commit if OK, rollback if an error is raised
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchall() if (fetch and cur.description) else []
    except psycopg2.Error as exc:
        raise DatabaseError(_friendly(exc)) from exc
    finally:
        conn.close()


@contextmanager
def transaction():
    """Several statements, ONE transaction:  with transaction() as cur: cur.execute(...); cur.execute(...)"""
    conn = connect()
    try:
        with conn:
            with conn.cursor() as cur:
                yield cur
    except psycopg2.Error as exc:
        raise DatabaseError(_friendly(exc)) from exc
    finally:
        conn.close()


def fetch_all(sql: str, params=None) -> list[dict]:
    return [dict(row) for row in _run(sql, params, True)]


def fetch_one(sql: str, params=None) -> dict | None:
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params=None) -> None:
    _run(sql, params, False)


def test_connection() -> None:
    fetch_one("SELECT 1 AS ok")

