"""Pages shown to applicants. Every list, number and form here comes from / goes to PostgreSQL."""
from decimal import Decimal

from PyQt6.QtCore import QDate, QSize, Qt
from PyQt6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDateEdit, QFileDialog, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QStackedWidget, QTextEdit, QVBoxLayout, QWidget,
)

from db import applicant_service as svc
from db import auth_service
from db.database import DatabaseError
from db.session import Session

from .components import (
    Card, PageHeader, StatCard, StatusBadge, apply_filter, button, clear_layout, divider, fill_table,
    label, labeled, make_table, repolish, selected_row,
)
from .constants import DISTRICTS
from .dialogs import ApplicationDetailDialog, LicenseCertificateDialog, PaymentDialog
from .formatting import fmt_date, le, time_ago
from .icons import icon_pixmap
from .theme import PRIMARY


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


# ===================================================================== dashboard
class ApplicantDashboard(QWidget):
    def __init__(self, name: str, navigate):
        super().__init__()
        root = _page_layout(self)
        root.addWidget(PageHeader(f"Welcome back, {name.split()[0]}",
                                  "Here is an overview of your permits, licenses and payments."))

        stats = QHBoxLayout()
        stats.setSpacing(16)
        self.s_licenses = StatCard("license", "Active Licenses", "0", "", "#DCEFE4")
        self.s_pending = StatCard("clock", "Pending Applications", "0", "", "#F7EDC6")
        self.s_fees = StatCard("card", "Fees Due", le(0), "", "#F8DEDA")
        self.s_alerts = StatCard("bell", "Unread Alerts", "0", "", "#DDEBF7")
        for card in (self.s_licenses, self.s_pending, self.s_fees, self.s_alerts):
            stats.addWidget(card)
        root.addLayout(stats)

        mid = QHBoxLayout()
        mid.setSpacing(16)
        recent = Card()
        view_all = button("View all \u2192", "ghost")
        view_all.clicked.connect(lambda: navigate("applications"))
        recent.add_title("Recent Applications", view_all)
        self.table = make_table(["Reference", "Permit Type", "Submitted", "Status"])
        self.table.setMinimumHeight(240)
        recent.body.addWidget(self.table)
        self.empty = _empty_note("You have not applied for anything yet. Click \u201cNew Application\u201d to start.")
        recent.body.addWidget(self.empty)
        mid.addWidget(recent, 3)

        side = QVBoxLayout()
        side.setSpacing(16)
        actions = Card()
        actions.add_title("Quick Actions")
        for text, variant, target in (("New Application", "primary", "new"),
                                      ("Renew a License", None, "licenses"),
                                      ("Pay Outstanding Fees", None, "payments")):
            b = button(text, variant)
            b.setMinimumHeight(40)
            b.clicked.connect(lambda _=False, t=target: navigate(t))
            actions.body.addWidget(b)
        side.addWidget(actions)

        remind = Card()
        remind.add_title("Reminders")
        self.remind_box = QVBoxLayout()
        self.remind_box.setSpacing(8)
        remind.body.addLayout(self.remind_box)
        side.addWidget(remind)
        side.addStretch()
        mid.addLayout(side, 2)
        root.addLayout(mid)
        root.addStretch()

    def refresh(self):
        try:
            stats = svc.dashboard_stats(Session.applicant_id)
            apps = svc.my_applications(Session.applicant_id)
            notes = svc.reminders(Session.applicant_id)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        self.s_licenses.value_label.setText(str(stats["active_licenses"]))
        self.s_licenses.hint_label.setText(f"{stats['expiring_soon']} expiring within 30 days")
        self.s_pending.value_label.setText(str(stats["pending_applications"]))
        self.s_pending.hint_label.setText("Waiting for an officer")
        self.s_fees.value_label.setText(le(stats["fees_due"]))
        self.s_fees.hint_label.setText(f"{stats['unpaid_invoices']} unpaid invoice(s)")
        self.s_alerts.value_label.setText(str(stats["unread_alerts"]))
        self.s_alerts.hint_label.setText("Unread notifications")

        fill_table(self.table, [(a["reference_no"], a["permit_type"], fmt_date(a["submitted_at"]), a["status"])
                                for a in apps[:5]], status_cols=(3,))
        self.empty.setVisible(not apps)

        clear_layout(self.remind_box)
        if notes:
            for text in notes:
                self.remind_box.addWidget(label(f"\u2022  {text}", wrap=True))
        else:
            self.remind_box.addWidget(label("You are all caught up.", "muted"))


# ================================================================= my applications
class MyApplicationsPage(QWidget):
    def __init__(self, navigate):
        super().__init__()
        self.rows = []
        root = _page_layout(self)
        new = button("New Application", "primary")
        new.clicked.connect(lambda: navigate("new"))
        root.addWidget(PageHeader("My Applications", "Track and manage every permit or license request.", new))

        card = Card()
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by reference or permit type")
        self.search.setClearButtonEnabled(True)
        self.status = QComboBox()
        self.status.addItems(["All", "Pending", "Under Review", "Info Requested", "Approved", "Rejected", "Withdrawn"])
        self.status.setMinimumWidth(170)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.status)
        card.body.addLayout(bar)

        self.table = make_table(["Reference", "Permit Type", "Submitted", "Fee", "Status"])
        self.table.setMinimumHeight(340)
        self.table.doubleClicked.connect(self._view)
        card.body.addWidget(self.table)
        self.empty = _empty_note("You have no applications yet.")
        card.body.addWidget(self.empty)

        actions = QHBoxLayout()
        actions.addStretch()
        view = button("View Details")
        view.clicked.connect(self._view)
        withdraw = button("Withdraw Application", "danger")
        withdraw.clicked.connect(self._withdraw)
        actions.addWidget(view)
        actions.addWidget(withdraw)
        card.body.addLayout(actions)
        root.addWidget(card)
        root.addStretch()

        self.search.textChanged.connect(self._filter)
        self.status.currentTextChanged.connect(self._filter)

    def _filter(self, *_):
        apply_filter(self.table, self.search.text(), 4, self.status.currentText())

    def refresh(self):
        try:
            self.rows = svc.my_applications(Session.applicant_id)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        fill_table(self.table, [(r["reference_no"], r["permit_type"], fmt_date(r["submitted_at"]),
                                 le(r["fee_amount"]), r["status"]) for r in self.rows], status_cols=(4,))
        self.empty.setVisible(not self.rows)
        self._filter()

    def _selected(self):
        r = selected_row(self.table)
        return self.rows[r] if 0 <= r < len(self.rows) else None

    def _view(self, *_):
        app = self._selected()
        if not app:
            return
        try:
            docs = svc.application_documents(app["application_id"])
        except DatabaseError as exc:
            _warn(self, exc)
            return
        ApplicationDetailDialog(app, docs, self).exec()

    def _withdraw(self):
        app = self._selected()
        if not app:
            QMessageBox.information(self, "Withdraw", "Select an application first.")
            return
        if QMessageBox.question(self, "Withdraw application",
                                f"Withdraw application {app['reference_no']}? This cannot be undone."
                                ) != QMessageBox.StandardButton.Yes:
            return
        try:
            svc.withdraw_application(app["application_id"], Session.user_id)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        QMessageBox.information(self, "Withdrawn", "Your application has been withdrawn.")
        self.refresh()


# ================================================================ new application
class NewApplicationPage(QWidget):
    STEPS = ["Permit Type", "Your Details", "Documents", "Review & Submit"]

    def __init__(self, navigate):
        super().__init__()
        self.navigate = navigate
        self.step = 0
        self.types = []
        self.files = {}
        root = _page_layout(self)
        root.addWidget(PageHeader("New Application", "Complete the four steps below to apply for a permit or license."))

        steps = QHBoxLayout()
        steps.setSpacing(10)
        self.step_labels = []
        for i, name in enumerate(self.STEPS, 1):
            lbl = label(f"{i}   {name}", "step")
            self.step_labels.append(lbl)
            steps.addWidget(lbl)
        steps.addStretch()
        root.addLayout(steps)

        card = Card(margins=(24, 22, 24, 20))
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_type_step())
        self.stack.addWidget(self._build_details_step())
        self.docs_page = QWidget()
        self.docs_layout = QVBoxLayout(self.docs_page)
        self.docs_layout.setContentsMargins(0, 0, 0, 0)
        self.stack.addWidget(self.docs_page)
        self.review_page = QWidget()
        self.review_layout = QVBoxLayout(self.review_page)
        self.review_layout.setContentsMargins(0, 0, 0, 0)
        self.stack.addWidget(self.review_page)
        card.body.addWidget(self.stack)
        card.body.addWidget(divider())

        nav = QHBoxLayout()
        self.cancel_btn = button("Cancel")
        self.cancel_btn.clicked.connect(lambda: navigate("applications"))
        self.back_btn = button("\u2190 Back")
        self.back_btn.clicked.connect(lambda: self.go(self.step - 1))
        self.next_btn = button("Next \u2192", "primary")
        self.next_btn.clicked.connect(self._next)
        self.submit_btn = button("Submit Application", "gold")
        self.submit_btn.clicked.connect(self._submit)
        nav.addWidget(self.cancel_btn)
        nav.addStretch()
        nav.addWidget(self.back_btn)
        nav.addWidget(self.next_btn)
        nav.addWidget(self.submit_btn)
        card.body.addLayout(nav)
        root.addWidget(card)
        root.addStretch()
        self.go(0)

    # -- step builders
    def _build_type_step(self) -> QWidget:
        page = QWidget()
        row = QHBoxLayout(page)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(24)
        left = QVBoxLayout()
        left.addWidget(label("Select the permit or license you need", "h2"))
        self.type_list = QListWidget()
        self.type_list.setMinimumHeight(280)
        self.type_list.currentRowChanged.connect(self._show_type)
        left.addWidget(self.type_list)
        row.addLayout(left, 3)

        info = Card(margins=(20, 18, 20, 18))
        self.info_name = label("", "h2", wrap=True)
        self.info_desc = label("", "muted", wrap=True)
        self.info_fee = label("")
        self.info_valid = label("")
        self.info_time = label("")
        self.info_docs = label("", wrap=True)
        for w in (self.info_name, self.info_desc, divider(), self.info_fee, self.info_valid, self.info_time,
                  label("Required documents", "fieldLabel"), self.info_docs):
            info.body.addWidget(w)
        info.body.addStretch()
        row.addWidget(info, 2)
        return page

    def _build_details_step(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(label("Your details", "h2"))
        lay.addWidget(label("These come from your profile. Change them in My Profile if something is wrong.", "muted"))
        self.f_name, self.f_nin, self.f_phone, self.f_email = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        self.f_district, self.f_address = QLineEdit(), QLineEdit()
        self.f_dob = QDateEdit()
        self.f_dob.setCalendarPopup(True)
        self.f_dob.setEnabled(False)
        for w in (self.f_name, self.f_nin, self.f_phone, self.f_email, self.f_district, self.f_address):
            w.setReadOnly(True)
        self.f_purpose = QTextEdit()
        self.f_purpose.setPlaceholderText("Briefly describe the purpose of this application")
        self.f_purpose.setFixedHeight(80)
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(12)
        grid.addWidget(labeled("Full name", self.f_name), 0, 0)
        grid.addWidget(labeled("National ID number", self.f_nin), 0, 1)
        grid.addWidget(labeled("Date of birth", self.f_dob), 1, 0)
        grid.addWidget(labeled("Phone number", self.f_phone), 1, 1)
        grid.addWidget(labeled("Email address", self.f_email), 2, 0)
        grid.addWidget(labeled("District", self.f_district), 2, 1)
        grid.addWidget(labeled("Residential address", self.f_address), 3, 0, 1, 2)
        grid.addWidget(labeled("Purpose of application", self.f_purpose), 4, 0, 1, 2)
        lay.addLayout(grid)
        return page

    # -- data
    def refresh(self):
        """Called every time the page is opened: reloads the permit list and your profile, and clears the form."""
        try:
            self.types = svc.permit_catalog()
            profile = svc.applicant_profile(Session.applicant_id)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        self.type_list.clear()
        for p in self.types:
            QListWidgetItem(f"{p['name']}   \u2022   {p['category']}", self.type_list)
        self._show_type(-1)
        if self.types:
            self.type_list.setCurrentRow(0)
        self.f_name.setText(profile["full_name"])
        self.f_nin.setText(profile["national_id"])
        self.f_phone.setText(profile["phone"] or "")
        self.f_email.setText(profile["email"])
        self.f_district.setText(profile["district"])
        self.f_address.setText(profile["address"] or "")
        if profile["date_of_birth"]:
            d = profile["date_of_birth"]
            self.f_dob.setDate(QDate(d.year, d.month, d.day))
        self.f_purpose.clear()
        self.files = {}
        self.go(0)

    def _selected_type(self):
        r = self.type_list.currentRow()
        return self.types[r] if 0 <= r < len(self.types) else None

    @staticmethod
    def _docs_of(p) -> list:
        return [d for d in (p["required_documents"] or "").split("\n") if d]

    def _show_type(self, row: int):
        self.files = {}
        if not (0 <= row < len(self.types)):
            self.info_name.setText("No permit types are available yet.")
            for w in (self.info_desc, self.info_fee, self.info_valid, self.info_time, self.info_docs):
                w.setText("")
            return
        p = self.types[row]
        self.info_name.setText(p["name"])
        self.info_desc.setText(p["description"] or "")
        self.info_fee.setText(f"Fee: {le(p['fee'])}")
        self.info_valid.setText(f"Validity: {p['validity_months']} month(s)")
        self.info_time.setText(f"Processing: about {p['processing_days']} working days")
        self.info_docs.setText("\n".join(f"\u2022  {d}" for d in self._docs_of(p)) or "None")

    def _build_docs_step(self):
        clear_layout(self.docs_layout)
        p = self._selected_type()
        self.docs_layout.addWidget(label("Upload the required documents", "h2"))
        self.docs_layout.addWidget(label("Accepted formats: PDF, JPG, PNG. Every document is required.", "muted"))
        for doc in self._docs_of(p):
            row = QHBoxLayout()
            name = label(doc)
            name.setMinimumWidth(260)
            status = label("No file chosen", "muted")
            if doc in self.files:
                status.setText("\u2713  " + self.files[doc].replace("\\", "/").split("/")[-1])
                status.setStyleSheet("color:#136B3D; font-weight:600;")
            browse = button("Browse\u2026")
            browse.clicked.connect(lambda _=False, d=doc, s=status: self._pick(d, s))
            row.addWidget(name)
            row.addWidget(status, 1)
            row.addWidget(browse)
            self.docs_layout.addLayout(row)
            self.docs_layout.addWidget(divider())
        self.docs_layout.addStretch()

    def _pick(self, doc: str, status_label):
        path, _ = QFileDialog.getOpenFileName(self, f"Choose file for {doc}", "", "Documents (*.pdf *.jpg *.jpeg *.png)")
        if path:
            self.files[doc] = path
            status_label.setText("\u2713  " + path.replace("\\", "/").split("/")[-1])
            status_label.setStyleSheet("color:#136B3D; font-weight:600;")

    def _build_review_step(self):
        clear_layout(self.review_layout)
        p = self._selected_type()
        self.review_layout.addWidget(label("Review your application", "h2"))
        rows = (("Permit type", p["name"]), ("Applicant", self.f_name.text()), ("National ID", self.f_nin.text()),
                ("Phone", self.f_phone.text()), ("District", self.f_district.text()),
                ("Documents attached", str(len(self.files))), ("Application fee", le(p["fee"])))
        for cap, val in rows:
            line = QHBoxLayout()
            c = label(cap, "muted")
            c.setMinimumWidth(170)
            line.addWidget(c)
            line.addWidget(label(val))
            line.addStretch()
            self.review_layout.addLayout(line)
        self.review_layout.addWidget(label("An invoice for the fee will be created. Pay it under Payments so an officer can approve "
                                           "your application.", "muted", wrap=True))
        self.declare = QCheckBox("I declare that the information and documents supplied are true and complete.")
        self.review_layout.addSpacing(10)
        self.review_layout.addWidget(self.declare)
        self.review_layout.addStretch()

    # -- navigation
    def go(self, step: int):
        self.step = max(0, min(step, len(self.STEPS) - 1))
        if self.step == 2:
            self._build_docs_step()
        if self.step == 3:
            self._build_review_step()
        self.stack.setCurrentIndex(self.step)
        for i, lbl in enumerate(self.step_labels):
            lbl.setProperty("state", "active" if i == self.step else "done" if i < self.step else "todo")
            repolish(lbl)
        last = self.step == len(self.STEPS) - 1
        self.back_btn.setVisible(self.step > 0)
        self.next_btn.setVisible(not last)
        self.submit_btn.setVisible(last)

    def _next(self):
        p = self._selected_type()
        if self.step == 0 and p is None:
            QMessageBox.warning(self, "Permit type", "Please select a permit type.")
            return
        if self.step == 1 and not self.f_purpose.toPlainText().strip():
            QMessageBox.warning(self, "Purpose", "Please describe the purpose of your application.")
            return
        if self.step == 2:
            missing = [d for d in self._docs_of(p) if d not in self.files]
            if missing:
                QMessageBox.warning(self, "Documents missing", "Please upload:\n\u2022  " + "\n\u2022  ".join(missing))
                return
        self.go(self.step + 1)

    def _submit(self):
        if not self.declare.isChecked():
            QMessageBox.warning(self, "Declaration required", "Please tick the declaration before submitting.")
            return
        p = self._selected_type()
        try:
            ref = svc.submit_application(Session.applicant_id, p["permit_type_id"],
                                         self.f_purpose.toPlainText().strip(), dict(self.files))
        except (DatabaseError, OSError) as exc:
            _warn(self, exc)
            return
        QMessageBox.information(self, "Application submitted",
                                f"Your {p['name']} application has been submitted.\nReference: {ref}\n\n"
                                "Pay the fee under Payments so an officer can approve it.")
        self.navigate("applications")


# ===================================================================== payments
class PaymentsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.rows = []
        root = _page_layout(self)
        root.addWidget(PageHeader("Payments & Invoices", "Pay application fees and renewals."))
        stats = QHBoxLayout()
        stats.setSpacing(16)
        self.s_out = StatCard("card", "Outstanding", le(0), "0 unpaid invoices", "#F8DEDA")
        self.s_paid = StatCard("check", "Paid This Year", le(0), "0 payments", "#DCEFE4")
        self.s_over = StatCard("alert", "Overdue", le(0), "0 invoices", "#F7EDC6")
        for c in (self.s_out, self.s_paid, self.s_over):
            stats.addWidget(c)
        root.addLayout(stats)

        card = Card()
        card.add_title("Invoices")
        self.table = make_table(["Invoice No.", "Description", "Issued", "Due", "Amount", "Status"])
        self.table.setMinimumHeight(280)
        card.body.addWidget(self.table)
        self.empty = _empty_note("You have no invoices yet. One is created when you submit an application.")
        card.body.addWidget(self.empty)
        actions = QHBoxLayout()
        actions.addStretch()
        pay = button("Pay Selected Invoice", "primary")
        pay.clicked.connect(self._pay)
        actions.addWidget(pay)
        card.body.addLayout(actions)
        root.addWidget(card)
        root.addStretch()

    def refresh(self):
        try:
            self.rows = svc.invoices(Session.applicant_id)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        fill_table(self.table, [(r["invoice_no"], r["description"], fmt_date(r["issued_date"]), fmt_date(r["due_date"]),
                                 le(r["amount"]), r["status"]) for r in self.rows], status_cols=(5,))
        self.empty.setVisible(not self.rows)

        open_rows = [r for r in self.rows if r["status"] in ("Unpaid", "Overdue")]
        overdue = [r for r in self.rows if r["status"] == "Overdue"]
        year = QDate.currentDate().year()
        paid = [r for r in self.rows if r["status"] == "Paid" and r["paid_at"] and r["paid_at"].year == year]
        total = lambda rows: sum((r["amount"] for r in rows), Decimal(0))
        self.s_out.value_label.setText(le(total(open_rows)))
        self.s_out.hint_label.setText(f"{len(open_rows)} unpaid invoice(s)")
        self.s_paid.value_label.setText(le(total(paid)))
        self.s_paid.hint_label.setText(f"{len(paid)} payment(s)")
        self.s_over.value_label.setText(le(total(overdue)))
        self.s_over.hint_label.setText(f"{len(overdue)} invoice(s)")

    def _pay(self):
        r = selected_row(self.table)
        if not (0 <= r < len(self.rows)):
            QMessageBox.information(self, "Pay invoice", "Select an invoice first.")
            return
        inv = self.rows[r]
        if inv["status"] not in ("Unpaid", "Overdue"):
            QMessageBox.information(self, "Pay invoice", f"This invoice is already {inv['status'].lower()}.")
            return
        dialog = PaymentDialog(inv, self)
        if not dialog.exec():
            return
        method, phone = dialog.payment_details()
        try:
            ref = svc.pay_invoice(inv["invoice_id"], Session.user_id, method, inv["amount"], phone)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        QMessageBox.information(self, "Payment received", f"Thank you. Your payment was recorded.\nTransaction reference: {ref}")
        self.refresh()


# ===================================================================== licenses
class LicenseCard(Card):
    def __init__(self, lic: dict, on_view, on_renew):
        super().__init__(margins=(20, 18, 20, 18), spacing=8)
        status = lic["status"]
        top = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(icon_pixmap("license", PRIMARY, 30))
        top.addWidget(icon)
        top.addStretch()
        top.addWidget(StatusBadge(status))
        self.body.addLayout(top)
        self.body.addWidget(label(lic["permit_type"], "h2", wrap=True))
        self.body.addWidget(label(lic["license_no"], "muted"))
        self.body.addWidget(divider())
        self.body.addWidget(label(f"Issued:  {fmt_date(lic['issued_date'])}"))
        self.body.addWidget(label(f"Expires:  {fmt_date(lic['expiry_date'])}"))
        if lic.get("status_reason"):
            self.body.addWidget(label(f"Reason:  {lic['status_reason']}", "muted", wrap=True))
        row = QHBoxLayout()
        view = button("View Certificate")
        view.clicked.connect(lambda: on_view(lic))
        renew = button("Renew", "primary" if status in ("Expiring Soon", "Expired") else None)
        renew.clicked.connect(lambda: on_renew(lic))
        row.addWidget(view)
        row.addWidget(renew)
        self.body.addLayout(row)


class MyLicensesPage(QWidget):
    def __init__(self, navigate):
        super().__init__()
        self.navigate = navigate
        root = _page_layout(self)
        root.addWidget(PageHeader("My Licenses", "All permits and licenses issued to you."))
        self.grid = QGridLayout()
        self.grid.setSpacing(16)
        for c in range(3):
            self.grid.setColumnStretch(c, 1)
        root.addLayout(self.grid)
        self.empty = _empty_note("You have no licenses yet. A license appears here once an application is approved.")
        root.addWidget(self.empty)
        root.addStretch()

    def refresh(self):
        try:
            rows = svc.licenses(Session.applicant_id)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        clear_layout(self.grid)
        for i, lic in enumerate(rows):
            self.grid.addWidget(LicenseCard(lic, self._view, self._renew), i // 3, i % 3)
        self.empty.setVisible(not rows)

    def _view(self, lic: dict):
        LicenseCertificateDialog((lic["license_no"], lic["permit_type"], lic["holder_name"], fmt_date(lic["issued_date"]),
                                  fmt_date(lic["expiry_date"]), lic["status"]), self).exec()

    def _renew(self, lic: dict):
        try:
            invoice_no = svc.request_renewal(lic["license_id"], Session.user_id)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        QMessageBox.information(self, "Renewal requested",
                                f"Renewal invoice {invoice_no} has been created.\n"
                                "Pay it under Payments and the license is extended automatically.")
        self.navigate("payments")


# ================================================================= notifications
class NotificationsPage(QWidget):
    def __init__(self, on_change=None):
        super().__init__()
        self.on_change = on_change
        root = _page_layout(self)
        mark = button("Mark all as read")
        root.addWidget(PageHeader("Notifications", "Updates about your applications, payments and licenses.", mark))
        card = Card(margins=(8, 8, 8, 8))
        self.list = QListWidget()
        self.list.setObjectName("plain")
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.list.setMinimumHeight(420)
        card.body.addWidget(self.list)
        self.empty = _empty_note("You have no notifications yet.")
        card.body.addWidget(self.empty)
        root.addWidget(card)
        root.addStretch()
        mark.clicked.connect(self._mark_read)

    def refresh(self):
        try:
            rows = svc.notifications(Session.user_id)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        self.list.clear()
        for n in rows:
            item = QListWidgetItem(self.list)
            item.setSizeHint(QSize(0, 78))
            self.list.setItemWidget(item, self._row(n["title"], n["message"], time_ago(n["created_at"]), not n["is_read"]))
        self.empty.setVisible(not rows)

    def _row(self, title, msg, when, unread) -> QWidget:
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(14, 8, 14, 8)
        dot = label("\u25cf" if unread else "")
        dot.setFixedWidth(16)
        dot.setStyleSheet("color:#C9A227; font-size:14px;")
        col = QVBoxLayout()
        col.setSpacing(2)
        t = label(title)
        t.setStyleSheet("font-weight:700;" if unread else "font-weight:500;")
        col.addWidget(t)
        col.addWidget(label(msg, "muted", wrap=True))
        row.addWidget(dot)
        row.addLayout(col, 1)
        row.addWidget(label(when, "small"), 0, Qt.AlignmentFlag.AlignTop)
        return w

    def _mark_read(self):
        try:
            svc.mark_all_read(Session.user_id)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        self.refresh()
        if self.on_change:
            self.on_change()


# ====================================================================== profile
class ProfilePage(QWidget):
    def __init__(self):
        super().__init__()
        root = _page_layout(self)
        root.addWidget(PageHeader("My Profile", "Manage your personal information and security settings."))
        row = QHBoxLayout()
        row.setSpacing(16)

        personal = Card(margins=(22, 20, 22, 20), spacing=14)
        personal.add_title("Personal Information")
        self.p_name, self.p_nin, self.p_email = QLineEdit(), QLineEdit(), QLineEdit()
        self.p_phone, self.p_address = QLineEdit(), QLineEdit()
        self.p_nin.setReadOnly(True)
        self.p_district = QComboBox()
        self.p_district.addItems(DISTRICTS)
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(12)
        grid.addWidget(labeled("Full name", self.p_name), 0, 0)
        grid.addWidget(labeled("National ID number (cannot be changed)", self.p_nin), 0, 1)
        grid.addWidget(labeled("Email address", self.p_email), 1, 0)
        grid.addWidget(labeled("Phone number", self.p_phone), 1, 1)
        grid.addWidget(labeled("District", self.p_district), 2, 0)
        grid.addWidget(labeled("Residential address", self.p_address), 2, 1)
        personal.body.addLayout(grid)
        self.p_error = label("", "error")
        personal.body.addWidget(self.p_error)
        save = button("Save Changes", "primary")
        save.clicked.connect(self._save)
        personal.body.addWidget(save, 0, Qt.AlignmentFlag.AlignRight)
        row.addWidget(personal, 3)

        security = Card(margins=(22, 20, 22, 20), spacing=12)
        security.add_title("Change Password")
        self.pw_old, self.pw_new, self.pw_confirm = QLineEdit(), QLineEdit(), QLineEdit()
        for cap, field in (("Current password", self.pw_old), ("New password (min. 8 characters)", self.pw_new),
                           ("Confirm new password", self.pw_confirm)):
            field.setEchoMode(QLineEdit.EchoMode.Password)
            security.body.addWidget(labeled(cap, field))
        self.pw_error = label("", "error")
        security.body.addWidget(self.pw_error)
        update = button("Update Password", "gold")
        update.clicked.connect(self._change_password)
        security.body.addWidget(update, 0, Qt.AlignmentFlag.AlignRight)
        security.body.addStretch()
        row.addWidget(security, 2)
        root.addLayout(row)
        root.addStretch()

    def refresh(self):
        try:
            p = svc.applicant_profile(Session.applicant_id)
        except DatabaseError as exc:
            _warn(self, exc)
            return
        self.p_name.setText(p["full_name"])
        self.p_nin.setText(p["national_id"])
        self.p_email.setText(p["email"])
        self.p_phone.setText(p["phone"] or "")
        self.p_address.setText(p["address"] or "")
        self.p_district.setCurrentText(p["district"])
        self.p_error.setText("")
        self.pw_error.setText("")

    def _save(self):
        if not self.p_name.text().strip() or not self.p_email.text().strip():
            self.p_error.setText("Name and email are required.")
            return
        try:
            svc.update_profile(Session.user_id, Session.applicant_id, self.p_name.text(), self.p_phone.text(),
                               self.p_email.text(), self.p_district.currentText(), self.p_address.text())
        except DatabaseError as exc:
            self.p_error.setText(str(exc))
            return
        self.p_error.setText("")
        QMessageBox.information(self, "Profile", "Your profile has been saved.")

    def _change_password(self):
        if len(self.pw_new.text()) < 8:
            self.pw_error.setText("The new password must be at least 8 characters long.")
        elif self.pw_new.text() != self.pw_confirm.text():
            self.pw_error.setText("The new passwords do not match.")
        else:
            try:
                ok = auth_service.change_password(Session.user_id, self.pw_old.text(), self.pw_new.text())
            except DatabaseError as exc:
                self.pw_error.setText(str(exc))
                return
            if not ok:
                self.pw_error.setText("Your current password is incorrect.")
                return
            self.pw_error.setText("")
            for f in (self.pw_old, self.pw_new, self.pw_confirm):
                f.clear()
            QMessageBox.information(self, "Password", "Your password has been updated.")
