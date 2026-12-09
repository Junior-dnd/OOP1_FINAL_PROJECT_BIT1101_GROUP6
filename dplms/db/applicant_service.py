"""Database calls used by the applicant screens (views, functions and procedures from dplms_backend.sql)."""
import shutil
from pathlib import Path

from .database import execute, fetch_all, fetch_one, transaction

UPLOAD_ROOT = Path(__file__).resolve().parent.parent / "uploads"


# ------------------------------------------------------------------ dashboard
def dashboard_stats(applicant_id: int) -> dict:
    return fetch_one("SELECT * FROM fn_applicant_dashboard_stats(%s)", (applicant_id,))


def reminders(applicant_id: int) -> list[str]:
    lines = []
    for lic in fetch_all("SELECT license_no, expiry_date FROM vw_expiring_licenses WHERE applicant_id = %s ORDER BY expiry_date",
                         (applicant_id,)):
        lines.append(f"License {lic['license_no']} expires on {lic['expiry_date']:%d %b %Y}")
    for inv in fetch_all("SELECT invoice_no, due_date, status FROM vw_invoice_details "
                         "WHERE applicant_id = %s AND status IN ('Unpaid','Overdue') ORDER BY due_date", (applicant_id,)):
        word = "was due" if inv["status"] == "Overdue" else "is due"
        lines.append(f"{inv['invoice_no']} {word} on {inv['due_date']:%d %b %Y}")
    for app in fetch_all("SELECT reference_no, permit_type FROM vw_application_details "
                         "WHERE applicant_id = %s AND status = 'Info Requested'", (applicant_id,)):
        lines.append(f"{app['permit_type']} ({app['reference_no']}) needs more information")
    return lines


# --------------------------------------------------------------- applications
def my_applications(applicant_id: int) -> list[dict]:
    return fetch_all("SELECT * FROM vw_application_details WHERE applicant_id = %s ORDER BY submitted_at DESC",
                     (applicant_id,))


def application_documents(application_id: int) -> list[dict]:
    return fetch_all("SELECT document_name, file_name, is_verified FROM application_documents "
                     "WHERE application_id = %s ORDER BY document_id", (application_id,))


def withdraw_application(application_id: int, user_id: int) -> None:
    execute("CALL sp_withdraw_application(%s, %s)", (application_id, user_id))


def permit_catalog() -> list[dict]:
    return fetch_all("SELECT * FROM vw_permit_type_catalog WHERE is_active ORDER BY name")


def submit_application(applicant_id: int, permit_type_id: int, purpose: str, files: dict) -> str:
    """Creates the application + fee invoice + document records in ONE transaction. Returns the reference no.
    files = {"National ID": "C:/path/id.pdf", ...}; the files are copied into the project's uploads/ folder."""
    folder = None
    try:
        with transaction() as cur:
            cur.execute("SELECT fn_submit_application(%s, %s, %s) AS ref", (applicant_id, permit_type_id, purpose or None))
            ref = cur.fetchone()["ref"]
            cur.execute("SELECT application_id FROM applications WHERE reference_no = %s", (ref,))
            application_id = cur.fetchone()["application_id"]

            folder = UPLOAD_ROOT / ref
            folder.mkdir(parents=True, exist_ok=True)
            for i, (doc_name, source) in enumerate(files.items(), 1):
                target = folder / f"{i}_{Path(source).name}"
                shutil.copy2(source, target)
                cur.execute("SELECT fn_attach_document(%s, %s, %s, %s)",
                            (application_id, doc_name, Path(source).name, str(target)))
        return ref
    except Exception:
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)
        raise


# ------------------------------------------------------------------- payments
def invoices(applicant_id: int) -> list[dict]:
    return fetch_all("SELECT * FROM vw_invoice_details WHERE applicant_id = %s ORDER BY issued_date DESC, invoice_id DESC",
                     (applicant_id,))


def pay_invoice(invoice_id: int, user_id: int, method: str, amount, phone: str | None) -> str:
    row = fetch_one("SELECT fn_pay_invoice(%s, %s, %s, %s, %s) AS ref", (invoice_id, user_id, method, amount, phone))
    return row["ref"]


# ------------------------------------------------------------------- licenses
def licenses(applicant_id: int) -> list[dict]:
    return fetch_all("SELECT * FROM vw_license_details WHERE applicant_id = %s ORDER BY issued_date DESC", (applicant_id,))


def request_renewal(license_id: int, user_id: int) -> str:
    row = fetch_one("SELECT fn_request_license_renewal(%s, %s) AS invoice_no", (license_id, user_id))
    return row["invoice_no"]


# -------------------------------------------------------------- notifications
def notifications(user_id: int) -> list[dict]:
    return fetch_all("SELECT title, message, is_read, created_at FROM notifications "
                     "WHERE user_id = %s ORDER BY created_at DESC, notification_id DESC LIMIT 100", (user_id,))


def unread_count(user_id: int) -> int:
    return fetch_one("SELECT count(*) AS n FROM notifications WHERE user_id = %s AND NOT is_read", (user_id,))["n"]


def mark_all_read(user_id: int) -> None:
    execute("CALL sp_mark_notifications_read(%s)", (user_id,))


# --------------------------------------------------------------------- profile
def applicant_profile(applicant_id: int) -> dict:
    return fetch_one(
        "SELECT d.full_name, d.phone, d.email, d.district, d.national_id, ap.date_of_birth, ap.address "
        "FROM vw_applicant_directory d JOIN applicants ap ON ap.applicant_id = d.applicant_id "
        "WHERE d.applicant_id = %s", (applicant_id,))


def update_profile(user_id: int, applicant_id: int, full_name: str, phone: str, email: str, district: str, address: str) -> None:
    with transaction() as cur:
        cur.execute("UPDATE users SET full_name = %s, phone = %s, email = %s WHERE user_id = %s",
                    (full_name.strip(), phone.strip(), email.strip().lower(), user_id))
        cur.execute("UPDATE applicants SET address = %s, "
                    "district_id = (SELECT district_id FROM districts WHERE name = %s) WHERE applicant_id = %s",
                    (address.strip() or None, district, applicant_id))
