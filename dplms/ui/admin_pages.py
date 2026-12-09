"""Pages shown to administrators / licensing officers. Every list and number comes from PostgreSQL."""
import csv
from datetime import date, timedelta

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QFileDialog, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
    QMessageBox, QProgressBar, QSplitter, QTextEdit, QVBoxLayout, QWidget,
)

from db import admin_service as svc
from db.database import DatabaseError
from db.session import Session

from .components import (
    BarChart, Card, PageHeader, StatCard, StatusBadge, apply_filter, button, clear_layout, divider, fill_table,
    label, make_table, selected_row,
)
from .dialogs import LicenseCertificateDialog, PermitTypeDialog
from .formatting import fmt_date, le


def _page_layout(widget: QWidget) -> QVBoxLayout:
    widget.setObjectName("page")
    lay = QVBoxLayout(widget)
    lay.setContentsMargins(28, 24, 28, 24)
    lay.setSpacing(18)
    return lay


def _warn(parent, exc) -> None:
    QMessageBox.warning(parent, "Something went wrong", str(exc))


def _empty_note(text: str) -> QLabel:
    note = label(text, "muted", wrap=True)
    note.setAlignment(Qt.AlignmentFlag.AlignCenter)
    note.setMinimumHeight(40)
    return note


def _search_bar(placeholder: str, statuses: list[str] | None = None):
    bar = QHBoxLayout()
    search = QLineEdit()
    search.setPlaceholderText(placeholder)
    search.setClearButtonEnabled(True)
    bar.addWidget(search, 1)
    combo = None
    if statuses:
        combo = QComboBox()
        combo.addItems(["All"] + statuses)
        combo.setMinimumWidth(170)
        bar.addWidget(combo)
    return bar, search, combo


# ================================================================== dashboard
class AdminDashboard(QWidget):
    def __init__(self, navigate):
        super().__init__()
        root = _page_layout(self)
        root.addWidget(PageHeader("Administration Dashboard", "Live overview of permit and license activity."))

        stats = QHBoxLayout()
        stats.setSpacing(16)
        self.s_total = StatCard("inbox", "Total Applications", "0", "", "#DDEBF7")
        self.s_pending = StatCard("clock", "Pending Review", "0", "", "#F7EDC6")
        self.s_approved = StatCard("check", "Approved This Month", "0", "", "#DCEFE4")
        self.s_revenue = StatCard("coin", "Revenue This Month", le(0), "", "#F7EDC6")
        for c in (self.s_total, self.s_pending, self.s_approved, self.s_revenue):
            stats.addWidget(c)
        root.addLayout(stats)

        mid = QHBoxLayout()
        mid.setSpacing(16)
        chart_card = Card()
        chart_card.add_title("Applications per Month")
        self.chart = BarChart([])
        chart_card.body.addWidget(self.chart)
        self.chart_empty = _empty_note("No applications have been submitted yet.")
        chart_card.body.addWidget(self.chart_empty)
        mid.addWidget(chart_card, 3)

        cat = Card()
        cat.add_title("By Category")
        self.cat_box = QVBoxLayout()
        self.cat_box.setSpacing(6)
        cat.body.addLayout(self.cat_box)
        cat.body.addStretch()
        mid.addWidget(cat, 2)
        root.addLayout(mid)

        queue = Card()
        go = button("Open review queue \u2192", "ghost")
        go.clicked.connect(lambda: navigate("review"))
        queue.add_title("Awaiting Review", go)
        self.table = make_table(["Reference", "Applicant", "Permit Type", "Submitted", "Status"])
        self.table.setMinimumHeight(220)
        queue.body.addWidget(self.table)
        self.queue_empty = _empty_note("Nothing is waiting for review.")
        queue.body.addWidget(self.queue_empty)
        root.addWidget(queue)
        root.addStretch()

    def refresh(self):
        try:
            stats = svc.dashboard_stats()
            months = svc.monthly_applications()
            cats = svc.category_share()
            queue = svc.review_queue()
        except DatabaseError as exc:
            _warn(self, exc)
            return
        self.s_total.value_label.setText(str(stats["total_applications"]))
        self.s_total.hint_label.setText("All time")
        self.s_pending.value_label.setText(str(stats["pending_review"]))
        self.s_pending.hint_label.setText(f"{stats['older_than_7_days']} older than 7 days")
        self.s_approved.value_label.setText(str(stats["approved_this_month"]))
        rate = stats["approval_rate"]
        self.s_approved.hint_label.setText(f"Approval rate {rate}%" if rate is not None else "No decisions yet")
        self.s_revenue.value_label.setText(le(stats["revenue_this_month"]))
        self.s_revenue.hint_label.setText("Fees collected")

        self.chart.set_data([(m["month_label"], int(m["total_applications"])) for m in months])
        self.chart.setVisible(bool(months))
        self.chart_empty.setVisible(not months)

        clear_layout(self.cat_box)
        if not cats:
            self.cat_box.addWidget(label("No data yet.", "muted"))
        for c in cats:
            row = QHBoxLayout()
            row.addWidget(label(c["category"]))
            row.addStretch()
            row.addWidget(label(f"{int(c['percentage'] or 0)}%", "muted"))
            self.cat_box.addLayout(row)
            bar = QProgressBar()
            bar.setValue(int(c["percentage"] or 0))
            bar.setTextVisible(False)
            self.cat_box.addWidget(bar)

        fill_table(self.table, [(q["reference_no"], q["applicant_name"], q["permit_type"], fmt_date(q["submitted_at"]),
                                 q["status"]) for q in queue[:5]], status_cols=(4,))
        self.queue_empty.setVisible(not queue)


# ============================================================== review applications
class ReviewApplicationsPage(QWidget):
    OPEN = ("Pending", "Under Review", "Info Requested")

    def __init__(self):
        super().__init__()
        self.rows = []
        self.current_id = None
        root = _page_layout(self)
        root.addWidget(PageHeader("Review Applications", "Verify documents and approve, reject or request more information."))

        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)

        left = Card()
        bar, self.search, self.status = _search_bar(
            "Search applicant or reference", ["Pending", "Under Review", "Info Requested", "Approved", "Rejected", "Withdrawn"])
        left.body.addLayout(bar)
        self.table = make_table(["Reference", "Applicant", "Permit Type", "Submitted", "Status"])
        self.table.setMinimumHeight(480)
        left.body.addWidget(self.table)
        self.empty = _empty_note("No applications have been submitted yet.")
        left.body.addWidget(self.empty)
        split.addWidget(left)

        self.detail = Card(margins=(20, 18, 20, 18), spacing=10)
        self.detail.setMinimumWidth(380)
        self.d_ref = label("Select an application", "h2")
        self.d_badge = StatusBadge("")
        self.d_badge.setVisible(False)
        head = QHBoxLayout()
        head.addWidget(self.d_ref)
        head.addStretch()
        head.addWidget(self.d_badge)
        self.detail.body.addLayout(head)
        self.d_applicant = label("")
        self.d_permit = label("", "muted")
        self.d_meta = label("", "muted", wrap=True)
        self.d_purpose = label("", wrap=True)
        for w in (self.d_applicant, self.d_permit, self.d_meta, self.d_purpose, divider(),
                  label("Documents (tick to verify)", "fieldLabel")):
            self.detail.body.addWidget(w)
        self.docs_box = QVBoxLayout()
        self.docs_box.setSpacing(6)
        self.detail.body.addLayout(self.docs_box)
        self.detail.body.addWidget(label("Officer notes (required for Reject / Request Info)", "fieldLabel"))
        self.notes = QTextEdit()
        self.notes.setPlaceholderText("Explain the decision to the applicant\u2026")
        self.notes.setFixedHeight(90)
        self.detail.body.addWidget(self.notes)

        grid = QGridLayout()
        grid.setSpacing(8)
        self.btn_review = button("Mark Under Review")
        self.btn_info = button("Request Info")
        self.btn_reject = button("Reject", "danger")
        self.btn_approve = button("Approve", "primary")
        grid.addWidget(self.btn_review, 0, 0)
        grid.addWidget(self.btn_info, 0, 1)
        grid.addWidget(self.btn_reject, 1, 0)
        grid.addWidget(self.btn_approve, 1, 1)
        self.detail.body.addLayout(grid)
        self.detail.body.addStretch()
        split.addWidget(self.detail)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 2)
        root.addWidget(split)

        self.table.itemSelectionChanged.connect(self._show_selected)
        self.btn_review.clicked.connect(lambda: self._decide("Under Review"))
        self.btn_info.clicked.connect(lambda: self._decide("Info Requested"))
        self.btn_reject.clicked.connect(lambda: self._decide("Rejected"))
        self.btn_approve.clicked.connect(lambda: self._decide("Approved"))
        self.search.textChanged.connect(self._filter)
        self.status.currentTextChanged.connect(self._filter)
        self._set_enabled(False)

    def _filter(self, *_):
        apply_filter(self.table, self.search.text(), 4, self.status.currentText())

    def _set_enabled(self, on: bool):
        for w in (self.notes, self.btn_review, self.btn_info, self.btn_reject, self.btn_approve):
            w.setEnabled(on)

    def refresh(self):
        try:
            self.rows = svc.all_applications()
        except DatabaseError as exc:
            _warn(self, exc)
            return
        fill_table(self.table, [(r["reference_no"], r["applicant_name"], r["permit_type"], fmt_date(r["submitted_at"]),
                                 r["status"]) for r in self.rows], status_cols=(4,))
        self.empty.setVisible(not self.rows)
        self._filter()
        index = next((i for i, r in enumerate(self.rows) if r["application_id"] == self.current_id), None)
        if index is not None:
            self.table.selectRow(index)
        else:
            self._clear_detail()

    def _clear_detail(self):
        self.current_id = None
        self.d_ref.setText("Select an application")
        for w in (self.d_applicant, self.d_permit, self.d_meta, self.d_purpose):
            w.setText("")
        self.d_badge.setVisible(False)
        clear_layout(self.docs_box)
        self._set_enabled(False)

    def _show_selected(self):
        r = selected_row(self.table)
        if not (0 <= r < len(self.rows)):
            return
        app = self.rows[r]
        self.current_id = app["application_id"]
        self.d_ref.setText(app["reference_no"])
        self.d_badge.set_status(app["status"])
        self.d_badge.setVisible(True)
        self.d_applicant.setText(app["applicant_name"])
        self.d_permit.setText(app["permit_type"])
        self.d_meta.setText(f"Submitted {fmt_date(app['submitted_at'])}  \u2022  Fee {le(app['fee_amount'])}  \u2022  "
                            f"Payment: {app['payment_status'] or 'no fee'}")
        self.d_purpose.setText(f"Purpose: {app['purpose']}" if app["purpose"] else "")
        self.notes.setPlainText(app["officer_notes"] or "")
        try:
            docs = svc.application_documents(app["application_id"])
        except DatabaseError as exc:
            _warn(self, exc)
            docs = []
        clear_layout(self.docs_box)
        if not docs:
            self.docs_box.addWidget(label("No documents were uploaded.", "muted"))
        is_open = app["status"] in self.OPEN
        for d in docs:
            cb = QCheckBox(f"{d['document_name']}  ({d['file_name']})")
            cb.setChecked(d["is_verified"])
            cb.setEnabled(is_open)
            cb.toggled.connect(lambda on, doc_id=d["document_id"], box=cb: self._verify(doc_id, on, box))
            self.docs_box.addWidget(cb)
        self._set_enabled(is_open)
        self.btn_review.setEnabled(is_open and app["status"] != "Under Review")

    def _verify(self, document_id: int, on: bool, box: QCheckBox):
        try:
            svc.verify_document(document_id, Session.user_id, on)
        except DatabaseError as exc:
            _warn(self, exc)
            box.blockSignals(True)
            box.setChecked(not on)
            box.blockSignals(False)

    def _decide(self, new_status: str):
        r = selected_row(self.table)
        if not (0 <= r < len(self.rows)):
            return
        app = self.rows[r]
        if QMessageBox.question(self, "Confirm decision",
                                f"Set {app['reference_no']} to \u201c{new_status}\u201d?") != QMessageBox.StandardButton.Yes:
            return
        try:
            svc.decide(app["application_id"], Session.user_id, new_status, self.notes.toPlainText().strip())
        except DatabaseError as exc:
            _warn(self, exc)
            return
        self.refresh()


# =================================================================== permit types
class PermitTypesPage(QWidget):
    def __init__(self):
        super().__init__()
        self.types = []
        root = _page_layout(self)
        add = button("Add Permit Type", "primary")
        add.clicked.connect(self._add)
        root.addWidget(PageHeader("Permit Types", "Configure the permits and licenses citizens can apply for.", add))

        card = Card()
        self.table = make_table(["Code", "Name", "Category", "Fee", "Validity", "Processing", "Status"])
        self.table.setMinimumHeight(380)
        card.body.addWidget(self.table)
        self.empty = _empty_note("No permit types yet. Click \u201cAdd Permit Type\u201d.")
        card.body.addWidget(self.empty)
        row = QHBoxLayout()
        row.addStretch()
        edit = button("Edit")
        edit.clicked.connect(self._edit)
        toggle = button("Activate / Deactivate")
        toggle.clicked.connect(self._toggle)
        row.addWidget(edit)
        row.addWidget(toggle)
        card.body.addLayout(row)
        root.addWidget(card)
        root.addStretch()

    def refresh(self):
        try:
            self.types = svc.permit_types()
        except DatabaseError as exc:
            _warn(self, exc)
            return
        fill_table(self.table, [(p["code"], p["name"], p["category"], le(p["fee"]), f"{p['validity_months']} mo",
                                 f"{p['processing_days']} days", "Active" if p["is_active"] else "Inactive")
                                for p in self.types], status_cols=(6,))
        self.empty.setVisible(not self.types)

    def _selected(self):
        r = selected_row(self.table)
        return self.types[r] if 0 <= r < len(self.types) else None

    def _add(self):
        dialog = PermitTypeDialog(parent=self)
        if dialog.exec():
            try:
                svc.save_permit_type(dialog.get_data())
            except DatabaseError as exc:
                _warn(self, exc)
                return
            self.refresh()

    def _edit(self):
        p = self._selected()
        if not p:
            QMessageBox.information(self, "Edit", "Select a permit type first.")
            return
        data = {"code": p["code"], "name": p["name"], "category": p["category"], "fee": float(p["fee"]),
                "validity": p["validity_months"], "days": p["processing_days"], "active": p["is_active"],
                "desc": p["description"] or "", "docs": [d for d in (p["required_documents"] or "").split("\n") if d]}
        dialog = PermitTypeDialog(data, self)
        if dialog.exec():
            try:
                svc.save_permit_type(dialog.get_data(), p["permit_type_id"])
            except DatabaseError as exc:
                _warn(self, exc)
                return
            self.refresh()

    def _toggle(self):
        p = self._selected()
        if not p:
            QMessageBox.information(self, "Permit type", "Select a permit type first.")
            return
        try:
            svc.set_permit_active(p["permit_type_id"], not p["is_active"])
        except DatabaseError as exc:
            _warn(self, exc)
            return
        self.refresh()


# ================================================================ issued licenses
class IssuedLicensesPage(QWidget):
    def __init__(self):
        super().__init__()
        self.rows = []
        root = _page_layout(self)
        root.addWidget(PageHeader("Issued Licenses", "Search, renew, suspend or revoke licenses."))
        card = Card()
        bar, self.search, self.status = _search_bar(
            "Search by number, holder or type", ["Active", "Expiring Soon", "Expired", "Suspended", "Revoked"])
        card.body.addLayout(bar)
        self.table = make_table(["License No.", "Type", "Holder", "Issued", "Expires", "Status"])
        self.table.setMinimumHeight(380)
        card.body.addWidget(self.table)
        self.empty = _empty_note("No licenses have been issued yet. They appear here when applications are approved.")
        card.body.addWidget(self.empty)

        row = QHBoxLayout()
        row.addStretch()
        view = button("View Certificate")
        view.clicked.connect(self._view)
        renew = button("Create Renewal Invoice")
        renew.clicked.connect(self._renew)
        reinstate = button("Reinstate")
        reinstate.clicked.connect(lambda: self._change("Active", "Reinstate", ask_reason=False))
        suspend = button("Suspend", "gold")
        suspend.clicked.connect(lambda: self._change("Suspended", "Suspend"))
        revoke = button("Revoke", "danger")
        revoke.clicked.connect(lambda: self._change("Revoked", "Revoke"))
        for b in (view, renew, reinstate, suspend, revoke):
            row.addWidget(b)
        card.body.addLayout(row)
        root.addWidget(card)
        root.addStretch()
        self.search.textChanged.connect(self._filter)
        self.status.currentTextChanged.connect(self._filter)

    def _filter(self, *_):
        apply_filter(self.table, self.search.text(), 5, self.status.currentText())

    def refresh(self):
        try:
            self.rows = svc.issued_licenses()
        except DatabaseError as exc:
            _warn(self, exc)
            return
        fill_table(self.table, [(r["license_no"], r["permit_type"], r["holder_name"], fmt_date(r["issued_date"]),
                                 fmt_date(r["expiry_date"]), r["status"]) for r in self.rows], status_cols=(5,))
        self.empty.setVisible(not self.rows)
        self._filter()

    def _selected(self):
        r = selected_row(self.table)
        if not (0 <= r < len(self.rows)):
            QMessageBox.information(self, "License", "Select a license first.")
            return None
        return self.rows[r]

    def _view(self):
        lic = self._selected()
        if lic:
            LicenseCertificateDialog((lic["license_no"], lic["permit_type"], lic["holder_name"], fmt_date(lic["issued_date"]),
                                      fmt_date(lic["expiry_date"]), lic["status"]), self).exec()

    def _renew(self):
        lic = self._selected()
        if not lic:
            return
        try:
            invoice_no = svc.request_renewal(lic["license_id"], Session.user_id)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        QMessageBox.information(self, "Renewal", f"Renewal invoice {invoice_no} created for {lic['holder_name']}.\n"
                                                 "The license is extended automatically when it is paid.")

    def _change(self, new_status: str, verb: str, ask_reason: bool = True):
        lic = self._selected()
        if not lic:
            return
        reason = None
        if ask_reason:
            reason, ok = QInputDialog.getText(self, f"{verb} license", f"Reason for {verb.lower()}ing {lic['license_no']}:")
            if not ok:
                return
        elif QMessageBox.question(self, verb, f"{verb} license {lic['license_no']}?") != QMessageBox.StandardButton.Yes:
            return
        try:
            svc.change_license_status(lic["license_id"], Session.user_id, new_status, reason.strip() if reason else None)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        self.refresh()


# =================================================================== applicants
class ApplicantsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.rows = []
        root = _page_layout(self)
        root.addWidget(PageHeader("Applicants", "Registered citizens and businesses."))
        card = Card()
        bar, self.search, _ = _search_bar("Search by name, email or district")
        card.body.addLayout(bar)
        self.table = make_table(["ID", "Name", "Phone", "Email", "District", "Registered", "Applications"])
        self.table.setMinimumHeight(380)
        card.body.addWidget(self.table)
        self.empty = _empty_note("No applicants have registered yet.")
        card.body.addWidget(self.empty)
        row = QHBoxLayout()
        row.addStretch()
        view = button("View Profile")
        view.clicked.connect(self._view)
        row.addWidget(view)
        card.body.addLayout(row)
        root.addWidget(card)
        root.addStretch()
        self.search.textChanged.connect(lambda t: apply_filter(self.table, t))

    def refresh(self):
        try:
            self.rows = svc.applicants()
        except DatabaseError as exc:
            _warn(self, exc)
            return
        fill_table(self.table, [(r["applicant_code"], r["full_name"], r["phone"] or "-", r["email"], r["district"],
                                 fmt_date(r["registered_at"]), r["applications_count"]) for r in self.rows])
        self.empty.setVisible(not self.rows)
        apply_filter(self.table, self.search.text())

    def _view(self):
        r = selected_row(self.table)
        if 0 <= r < len(self.rows):
            a = self.rows[r]
            QMessageBox.information(self, a["full_name"],
                                    f"ID: {a['applicant_code']}\nNational ID: {a['national_id']}\nPhone: {a['phone'] or '-'}\n"
                                    f"Email: {a['email']}\nDistrict: {a['district']}\nRegistered: {fmt_date(a['registered_at'])}\n"
                                    f"Applications: {a['applications_count']}\nActive licenses: {a['active_licenses']}")


# ===================================================================== reports
class ReportsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.by_type = []
        root = _page_layout(self)
        root.addWidget(PageHeader("Reports & Analytics", "Applications and revenue for a period of your choice."))

        filt = Card(margins=(20, 14, 20, 14))
        row = QHBoxLayout()
        today = date.today()
        start = (today.replace(day=1) - timedelta(days=150)).replace(day=1)
        self.start = QDateEdit(QDate(start.year, start.month, start.day))
        self.end = QDateEdit(QDate(today.year, today.month, today.day))
        for d in (self.start, self.end):
            d.setCalendarPopup(True)
        gen = button("Generate", "primary")
        gen.clicked.connect(self.refresh)
        row.addWidget(label("From"))
        row.addWidget(self.start)
        row.addWidget(label("To"))
        row.addWidget(self.end)
        row.addStretch()
        row.addWidget(gen)
        filt.body.addLayout(row)
        root.addWidget(filt)

        stats = QHBoxLayout()
        stats.setSpacing(16)
        self.s_apps = StatCard("inbox", "Applications", "0", "In this period", "#DDEBF7")
        self.s_rate = StatCard("check", "Approval Rate", "-", "", "#DCEFE4")
        self.s_rev = StatCard("coin", "Revenue", le(0), "Fees collected", "#F7EDC6")
        self.s_days = StatCard("clock", "Avg. Processing", "-", "Days to a decision", "#F8DEDA")
        for c in (self.s_apps, self.s_rate, self.s_rev, self.s_days):
            stats.addWidget(c)
        root.addLayout(stats)

        chart = Card()
        chart.add_title("Revenue by Month (Le)")
        self.chart = BarChart([], "#1B7A4B")
        chart.body.addWidget(self.chart)
        root.addWidget(chart)

        tbl = Card()
        export = button("Export CSV")
        export.clicked.connect(self._export)
        tbl.add_title("Summary by Permit Type", export)
        self.table = make_table(["Permit Type", "Applications", "Approved", "Rejected", "Revenue"])
        self.table.setMinimumHeight(260)
        tbl.body.addWidget(self.table)
        self.empty = _empty_note("No permit types yet.")
        tbl.body.addWidget(self.empty)
        root.addWidget(tbl)
        root.addStretch()

    def refresh(self):
        d_from, d_to = self.start.date().toPyDate(), self.end.date().toPyDate()
        try:
            summary = svc.report_summary(d_from, d_to)
            self.by_type = svc.report_by_permit_type(d_from, d_to)
            months = svc.revenue_by_month(6)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        self.s_apps.value_label.setText(str(summary["total_applications"]))
        self.s_apps.hint_label.setText(f"{summary['approved_count']} approved")
        rate = summary["approval_rate"]
        self.s_rate.value_label.setText(f"{rate}%" if rate is not None else "-")
        self.s_rev.value_label.setText(le(summary["revenue_total"]))
        days = summary["avg_processing_days"]
        self.s_days.value_label.setText(f"{days} days" if days is not None else "-")
        self.chart.set_data([(m["month_label"], float(m["revenue"])) for m in months])
        fill_table(self.table, [(r["permit_type_name"], r["total_applications"], r["approved_count"], r["rejected_count"],
                                 le(r["revenue_total"])) for r in self.by_type])
        self.empty.setVisible(not self.by_type)

    def _export(self):
        if not self.by_type:
            QMessageBox.information(self, "Export", "There is nothing to export yet.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save report", "dplms_report.csv", "CSV files (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["Permit Type", "Applications", "Approved", "Rejected", "Revenue (Le)"])
            for r in self.by_type:
                writer.writerow([r["permit_type_name"], r["total_applications"], r["approved_count"],
                                 r["rejected_count"], r["revenue_total"]])
        QMessageBox.information(self, "Export", "The report was saved.")


# ==================================================================== audit log
class AuditLogPage(QWidget):
    def __init__(self):
        super().__init__()
        root = _page_layout(self)
        root.addWidget(PageHeader("Audit Log", "Every sensitive action recorded for accountability."))
        card = Card()
        bar, self.search, _ = _search_bar("Search user or action")
        card.body.addLayout(bar)
        self.table = make_table(["Timestamp", "User", "Action", "Details"])
        self.table.setMinimumHeight(440)
        card.body.addWidget(self.table)
        self.empty = _empty_note("No activity has been recorded yet.")
        card.body.addWidget(self.empty)
        root.addWidget(card)
        root.addStretch()
        self.search.textChanged.connect(lambda t: apply_filter(self.table, t))

    def refresh(self):
        try:
            rows = svc.audit_log()
        except DatabaseError as exc:
            _warn(self, exc)
            return
        fill_table(self.table, [(r["created_at"].strftime("%d %b %Y %H:%M"), r["user_name"], r["action"],
                                 " ".join(x for x in (r["entity_type"], r["entity_id"]) if x) +
                                 (f": {r['details']}" if r["details"] else "")) for r in rows])
        self.empty.setVisible(not rows)
        apply_filter(self.table, self.search.text())
