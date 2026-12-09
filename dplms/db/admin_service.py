"""Database calls used by the administrator / officer screens."""
from .database import execute, fetch_all, fetch_one, transaction


# ------------------------------------------------------------------ dashboard
def dashboard_stats() -> dict:
    return fetch_one("SELECT * FROM fn_admin_dashboard_stats()")


def monthly_applications() -> list[dict]:
    return fetch_all("SELECT month_label, total_applications FROM vw_monthly_applications ORDER BY month_start")


def category_share() -> list[dict]:
    return fetch_all("SELECT category, total_applications, percentage FROM vw_category_share "
                     "WHERE total_applications > 0 ORDER BY total_applications DESC")


def review_queue() -> list[dict]:
    return fetch_all("SELECT * FROM vw_review_queue")


# ---------------------------------------------------------------- applications
def all_applications() -> list[dict]:
    return fetch_all("SELECT * FROM vw_application_details ORDER BY submitted_at DESC")


def application_documents(application_id: int) -> list[dict]:
    return fetch_all("SELECT document_id, document_name, file_name, is_verified FROM application_documents "
                     "WHERE application_id = %s ORDER BY document_id", (application_id,))


def verify_document(document_id: int, officer_id: int, verified: bool) -> None:
    execute("CALL sp_verify_document(%s, %s, %s)", (document_id, officer_id, verified))


def decide(application_id: int, officer_id: int, new_status: str, notes: str | None) -> None:
    execute("CALL sp_decide_application(%s, %s, %s, %s)", (application_id, officer_id, new_status, notes or None))


# ----------------------------------------------------------------- permit types
def permit_types() -> list[dict]:
    return fetch_all("SELECT * FROM vw_permit_type_catalog ORDER BY name")


def save_permit_type(data: dict, permit_type_id: int | None = None) -> None:
    """Insert (permit_type_id=None) or update a permit type together with its required documents."""
    with transaction() as cur:
        cur.execute("INSERT INTO permit_categories (name) VALUES (%s) ON CONFLICT (name) DO NOTHING", (data["category"],))
        cur.execute("SELECT category_id FROM permit_categories WHERE name = %s", (data["category"],))
        category_id = cur.fetchone()["category_id"]
        values = (data["code"], data["name"], category_id, data["desc"] or None, data["fee"],
                  data["validity"], data["days"], data["active"])
        if permit_type_id is None:
            cur.execute("INSERT INTO permit_types (code, name, category_id, description, fee, validity_months, "
                        "processing_days, is_active) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING permit_type_id", values)
            permit_type_id = cur.fetchone()["permit_type_id"]
        else:
            cur.execute("UPDATE permit_types SET code = %s, name = %s, category_id = %s, description = %s, fee = %s, "
                        "validity_months = %s, processing_days = %s, is_active = %s WHERE permit_type_id = %s",
                        values + (permit_type_id,))
            cur.execute("DELETE FROM required_documents WHERE permit_type_id = %s", (permit_type_id,))
        for doc in data["docs"]:
            cur.execute("INSERT INTO required_documents (permit_type_id, document_name) VALUES (%s, %s) "
                        "ON CONFLICT DO NOTHING", (permit_type_id, doc))


def set_permit_active(permit_type_id: int, active: bool) -> None:
    execute("UPDATE permit_types SET is_active = %s WHERE permit_type_id = %s", (active, permit_type_id))


# --------------------------------------------------------------------- licenses
def issued_licenses() -> list[dict]:
    return fetch_all("SELECT * FROM vw_license_details ORDER BY issued_date DESC, license_id DESC")


def change_license_status(license_id: int, officer_id: int, new_status: str, reason: str | None) -> None:
    execute("CALL sp_change_license_status(%s, %s, %s, %s)", (license_id, officer_id, new_status, reason or None))


def request_renewal(license_id: int, officer_id: int) -> str:
    return fetch_one("SELECT fn_request_license_renewal(%s, %s) AS invoice_no", (license_id, officer_id))["invoice_no"]


# ------------------------------------------------------------------- applicants
def applicants() -> list[dict]:
    return fetch_all("SELECT * FROM vw_applicant_directory ORDER BY applicant_code")


# ---------------------------------------------------------------------- reports
def report_summary(date_from, date_to) -> dict:
    return fetch_one("SELECT * FROM fn_report_summary(%s, %s)", (date_from, date_to))


def report_by_permit_type(date_from, date_to) -> list[dict]:
    return fetch_all("SELECT * FROM fn_report_by_permit_type(%s, %s)", (date_from, date_to))


def revenue_by_month(months: int = 6) -> list[dict]:
    return fetch_all("SELECT month_label, revenue FROM fn_revenue_by_month(%s)", (months,))


# -------------------------------------------------------------------- audit log
def audit_log(limit: int = 500) -> list[dict]:
    return fetch_all("SELECT * FROM vw_audit_log LIMIT %s", (limit,))
