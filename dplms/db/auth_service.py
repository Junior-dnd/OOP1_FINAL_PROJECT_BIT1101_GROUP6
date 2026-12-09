"""Login, registration and password calls (they use the SQL functions from dplms_backend.sql)."""
from .database import fetch_one


def login(login_name: str, password: str) -> dict | None:
    """Returns {user_id, full_name, role_name, must_change_password, applicant_id} or None."""
    return fetch_one("SELECT * FROM fn_authenticate(%s, %s)", (login_name.strip(), password))


def register_applicant(full_name: str, email: str, phone: str, password: str,
                       national_id: str, district: str, dob=None, address=None) -> int:
    row = fetch_one(
        "SELECT fn_register_applicant(%s, %s, %s, %s, %s, %s, %s, %s) AS applicant_id",
        (full_name, email, phone, password, national_id, district, dob, address),
    )
    return row["applicant_id"]


def change_password(user_id: int, old_password: str, new_password: str) -> bool:
    row = fetch_one("SELECT fn_change_password(%s, %s, %s) AS ok", (user_id, old_password, new_password))
    return bool(row["ok"])
