"""Modal dialogs used across the DPLMS desktop GUI (UI only, no business logic)."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFormLayout, QFrame, QGridLayout, QHBoxLayout,
    QLineEdit, QMessageBox, QSpinBox, QStackedWidget, QTextEdit, QVBoxLayout, QWidget,
)

from db import auth_service
from db.database import DatabaseError

from .constants import DISTRICTS
from .formatting import fmt_date, le
from .components import StatusBadge, button, divider, label, labeled


# ------------------------------------------------------------------ register
class RegisterDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create Applicant Account")
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)
        lay.addWidget(label("Create your account", "h1"))
        lay.addWidget(label("Register to apply for permits and licenses online.", "muted"))

        self.first, self.last = QLineEdit(), QLineEdit()
        self.email, self.phone = QLineEdit(), QLineEdit()
        self.nin, self.district = QLineEdit(), QComboBox()
        self.pw, self.pw2 = QLineEdit(), QLineEdit()
        self.phone.setPlaceholderText("+232 76 000 000")
        self.email.setPlaceholderText("name@example.com")
        self.nin.setPlaceholderText("National ID number")
        self.district.addItems(DISTRICTS)
        for pw in (self.pw, self.pw2):
            pw.setEchoMode(QLineEdit.EchoMode.Password)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(12)
        grid.addWidget(labeled("First name", self.first), 0, 0)
        grid.addWidget(labeled("Last name", self.last), 0, 1)
        grid.addWidget(labeled("Email address", self.email), 1, 0)
        grid.addWidget(labeled("Phone number", self.phone), 1, 1)
        grid.addWidget(labeled("National ID number", self.nin), 2, 0)
        grid.addWidget(labeled("District", self.district), 2, 1)
        grid.addWidget(labeled("Password", self.pw), 3, 0)
        grid.addWidget(labeled("Confirm password", self.pw2), 3, 1)
        lay.addLayout(grid)

        self.terms = QCheckBox("I confirm the information provided is accurate and accept the terms of use.")
        lay.addWidget(self.terms)
        self.error = label("", "error")
        lay.addWidget(self.error)

        row = QHBoxLayout()
        row.addStretch()
        cancel = button("Cancel")
        cancel.clicked.connect(self.reject)
        create = button("Create Account", "primary")
        create.clicked.connect(self._submit)
        row.addWidget(cancel)
        row.addWidget(create)
        lay.addLayout(row)

    def _submit(self):
        fields = [self.first, self.last, self.email, self.phone, self.nin, self.pw, self.pw2]
        if any(not f.text().strip() for f in fields):
            self.error.setText("Please fill in all fields.")
        elif len(self.pw.text()) < 8:
            self.error.setText("Password must be at least 8 characters long.")
        elif self.pw.text() != self.pw2.text():
            self.error.setText("Passwords do not match.")
        elif not self.terms.isChecked():
            self.error.setText("You must accept the terms to continue.")
        else:
            try:
                auth_service.register_applicant(
                    f"{self.first.text().strip()} {self.last.text().strip()}",
                    self.email.text(), self.phone.text(), self.pw.text(),
                    self.nin.text(), self.district.currentText())
            except DatabaseError as exc:
                self.error.setText(str(exc))
                return
            QMessageBox.information(self, "Account created", "Your account has been created. You can now sign in.")
            self.accept()


class ChangePasswordDialog(QDialog):
    """Shown on first login (or when an admin reset the password)."""

    def __init__(self, user_id: int, old_password: str, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.old_password = old_password
        self.setWindowTitle("Set a new password")
        self.setMinimumWidth(420)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(12)
        lay.addWidget(label("Set a new password", "h1"))
        lay.addWidget(label("For your security, choose a new password before continuing.", "muted", wrap=True))
        self.new = QLineEdit()
        self.confirm = QLineEdit()
        for f in (self.new, self.confirm):
            f.setEchoMode(QLineEdit.EchoMode.Password)
        lay.addWidget(labeled("New password (at least 8 characters)", self.new))
        lay.addWidget(labeled("Confirm new password", self.confirm))
        self.error = label("", "error")
        lay.addWidget(self.error)
        row = QHBoxLayout()
        row.addStretch()
        cancel = button("Cancel")
        cancel.clicked.connect(self.reject)
        save = button("Save password", "primary")
        save.clicked.connect(self._save)
        row.addWidget(cancel)
        row.addWidget(save)
        lay.addLayout(row)

    def _save(self):
        if len(self.new.text()) < 8:
            self.error.setText("Password must be at least 8 characters long.")
        elif self.new.text() != self.confirm.text():
            self.error.setText("Passwords do not match.")
        else:
            try:
                ok = auth_service.change_password(self.user_id, self.old_password, self.new.text())
            except DatabaseError as exc:
                self.error.setText(str(exc))
                return
            if not ok:
                self.error.setText("Could not change the password. Please try again.")
                return
            self.accept()


# ------------------------------------------------------------ application detail
class ApplicationDetailDialog(QDialog):
    PROGRESS = {"Draft": 0, "Withdrawn": 1, "Pending": 2, "Under Review": 3, "Info Requested": 3, "Approved": 4, "Rejected": 4}
    STEPS = ["Application submitted", "Fee payment confirmed", "Under officer review", "Decision issued"]

    def __init__(self, app: dict, documents: list, parent=None):
        super().__init__(parent)
        status = app["status"]
        self.setWindowTitle(f"Application {app['reference_no']}")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(12)

        head = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(label(app["reference_no"], "h1"))
        col.addWidget(label(app["permit_type"], "muted"))
        head.addLayout(col)
        head.addStretch()
        head.addWidget(StatusBadge(status), 0, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(head)
        lay.addWidget(divider())

        info = QFormLayout()
        info.setHorizontalSpacing(24)
        info.setVerticalSpacing(8)
        info.addRow(label("Applicant", "muted"), label(app["applicant_name"]))
        info.addRow(label("Submitted", "muted"), label(fmt_date(app["submitted_at"])))
        info.addRow(label("Application fee", "muted"), label(le(app["fee_amount"])))
        info.addRow(label("Fee payment", "muted"), label(app.get("payment_status") or "No fee"))
        lay.addLayout(info)

        if app.get("officer_notes"):
            lay.addWidget(label("Officer note", "fieldLabel"))
            lay.addWidget(label(app["officer_notes"], wrap=True))

        lay.addWidget(label("Progress", "h2"))
        done = self.PROGRESS.get(status, 1)
        for i, step in enumerate(self.STEPS):
            reached = i < done
            dot = "\u25cf" if reached else "\u25cb"
            colour = "#136B3D" if reached else "#9AA7A0"
            text = step
            if status == "Rejected" and i == 3:
                dot, colour, text = "\u25cf", "#A93226", "Application rejected"
            if status == "Withdrawn" and i == 1:
                dot, colour, text = "\u25cf", "#9AA7A0", "Application withdrawn"
            row = label(f"{dot}   {text}")
            row.setStyleSheet(f"color:{colour}; font-weight:{'700' if reached else '400'};")
            lay.addWidget(row)

        lay.addWidget(label("Submitted documents", "h2"))
        if not documents:
            lay.addWidget(label("No documents were uploaded.", "muted"))
        for doc in documents:
            mark = "\u2713  " if doc["is_verified"] else "\u2022  "
            suffix = "   (verified)" if doc["is_verified"] else ""
            lay.addWidget(label(f"{mark}{doc['document_name']} - {doc['file_name']}{suffix}"))

        row = QHBoxLayout()
        row.addStretch()
        close = button("Close", "primary")
        close.clicked.connect(self.accept)
        row.addWidget(close)
        lay.addLayout(row)


# ------------------------------------------------------------------ certificate
class LicenseCertificateDialog(QDialog):
    def __init__(self, lic, parent=None):
        super().__init__(parent)
        number, ltype, holder, issued, expiry, status = lic
        self.setWindowTitle(f"License {number}")
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 20)
        lay.setSpacing(14)

        cert = QFrame()
        cert.setObjectName("certificate")
        cl = QVBoxLayout(cert)
        cl.setContentsMargins(32, 26, 32, 26)
        cl.setSpacing(8)
        for text, style in (
            ("REPUBLIC OF SIERRA LEONE", "font-size:11px; font-weight:700; letter-spacing:3px; color:#0F5132;"),
            (ltype.upper(), "font-size:20px; font-weight:800; color:#0F5132;"),
            ("This is to certify that", "font-size:12px; color:#6B7A72;"),
            (holder, "font-size:24px; font-weight:700; color:#1F2D26;"),
            ("is duly authorised under the provisions of the Digital Permit & License Management System.",
             "font-size:12px; color:#6B7A72;"),
        ):
            lbl = label(text, wrap=True)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet(style)
            cl.addWidget(lbl)

        grid = QGridLayout()
        grid.setContentsMargins(0, 12, 0, 0)
        for col, (cap, val) in enumerate((("License No.", number), ("Issued", issued), ("Expires", expiry))):
            c = label(cap, "small")
            c.setAlignment(Qt.AlignmentFlag.AlignCenter)
            v = label(val)
            v.setAlignment(Qt.AlignmentFlag.AlignCenter)
            v.setStyleSheet("font-weight:700;")
            grid.addWidget(c, 0, col)
            grid.addWidget(v, 1, col)
        cl.addLayout(grid)

        qr = label("QR\nVERIFY")
        qr.setFixedSize(84, 84)
        qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qr.setStyleSheet("border:2px dashed #C9A227; color:#C9A227; font-weight:700; font-size:11px;")
        cl.addWidget(qr, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(cert)

        row = QHBoxLayout()
        row.addWidget(StatusBadge(status))
        row.addStretch()
        pdf = button("Download PDF")
        pdf.clicked.connect(lambda: QMessageBox.information(self, "Download", "PDF export will be added with the logic layer."))
        close = button("Close", "primary")
        close.clicked.connect(self.accept)
        row.addWidget(pdf)
        row.addWidget(close)
        lay.addLayout(row)


# ---------------------------------------------------------------------- payment
class PaymentDialog(QDialog):
    METHODS = ["Orange Money", "Afrimoney", "Bank Transfer", "Debit / Credit Card"]
    DB_METHOD = {"Debit / Credit Card": "Card"}          # the database stores 'Card'

    def __init__(self, invoice: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pay Invoice")
        self.setMinimumWidth(480)
        self.phone_inputs = {}
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(12)
        lay.addWidget(label("Make a payment", "h1"))
        lay.addWidget(label(f"{invoice['invoice_no']}  \u2022  {invoice['description']}", "muted", wrap=True))

        total = label(le(invoice["amount"]))
        total.setStyleSheet("font-size:30px; font-weight:800; color:#0F5132;")
        lay.addWidget(total)
        lay.addWidget(label(f"Due {fmt_date(invoice['due_date'])}", "small"))
        lay.addWidget(divider())

        self.method = QComboBox()
        self.method.addItems(self.METHODS)
        lay.addWidget(labeled("Payment method", self.method))

        self.stack = QStackedWidget()
        for i, name in enumerate(self.METHODS):
            page = QWidget()
            pl = QVBoxLayout(page)
            pl.setContentsMargins(0, 0, 0, 0)
            pl.setSpacing(10)
            if i < 2:
                phone = QLineEdit()
                phone.setPlaceholderText("+232 7X XXX XXX")
                self.phone_inputs[name] = phone
                pl.addWidget(labeled("Mobile money number", phone))
            elif i == 2:
                ref = QLineEdit()
                ref.setPlaceholderText("Transfer reference")
                pl.addWidget(labeled("Transfer reference", ref))
            else:
                pl.addWidget(labeled("Card number", QLineEdit()))
                r = QHBoxLayout()
                r.addWidget(labeled("Expiry (MM/YY)", QLineEdit()))
                r.addWidget(labeled("CVV", QLineEdit()))
                pl.addLayout(r)
            self.stack.addWidget(page)
        self.method.currentIndexChanged.connect(self.stack.setCurrentIndex)
        lay.addWidget(self.stack)
        self.error = label("", "error")
        lay.addWidget(self.error)

        row = QHBoxLayout()
        row.addStretch()
        cancel = button("Cancel")
        cancel.clicked.connect(self.reject)
        pay = button(f"Pay {le(invoice['amount'])}", "primary")
        pay.clicked.connect(self._confirm)
        row.addWidget(cancel)
        row.addWidget(pay)
        lay.addLayout(row)

    def _confirm(self):
        name = self.method.currentText()
        phone = self.phone_inputs.get(name)
        if phone is not None and len(phone.text().strip()) < 8:
            self.error.setText("Please enter your mobile money number.")
            return
        self.accept()

    def payment_details(self):
        """(method as stored in the database, phone number or None)"""
        name = self.method.currentText()
        phone = self.phone_inputs.get(name)
        return self.DB_METHOD.get(name, name), (phone.text().strip() if phone is not None else None)


# ------------------------------------------------------------------ permit type
class PermitTypeDialog(QDialog):
    CATEGORIES = ["Business", "Transport", "Construction", "Trade", "Health", "Events", "Fisheries", "Other"]

    def __init__(self, data: dict | None = None, parent=None):
        super().__init__(parent)
        editing = data is not None
        data = data or {}
        self.setWindowTitle("Edit Permit Type" if editing else "Add Permit Type")
        self.setMinimumWidth(540)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(12)
        lay.addWidget(label("Edit permit type" if editing else "New permit type", "h1"))

        self.code = QLineEdit(data.get("code", ""))
        self.name = QLineEdit(data.get("name", ""))
        self.category = QComboBox()
        self.category.addItems(self.CATEGORIES)
        if data.get("category") in self.CATEGORIES:
            self.category.setCurrentText(data["category"])
        self.fee = QDoubleSpinBox()
        self.fee.setRange(0, 10_000_000)
        self.fee.setPrefix("Le ")
        self.fee.setDecimals(2)
        self.fee.setValue(data.get("fee", 0))
        self.validity = QSpinBox()
        self.validity.setRange(1, 240)
        self.validity.setSuffix(" months")
        self.validity.setValue(data.get("validity", 12))
        self.days = QSpinBox()
        self.days.setRange(1, 90)
        self.days.setSuffix(" days")
        self.days.setValue(data.get("days", 7))
        self.docs = QTextEdit("\n".join(data.get("docs", [])))
        self.docs.setPlaceholderText("One required document per line")
        self.docs.setFixedHeight(90)
        self.desc = QTextEdit(data.get("desc", ""))
        self.desc.setFixedHeight(70)
        self.active = QCheckBox("Permit type is active and open for applications")
        self.active.setChecked(data.get("active", True))

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(12)
        grid.addWidget(labeled("Code", self.code), 0, 0)
        grid.addWidget(labeled("Name", self.name), 0, 1)
        grid.addWidget(labeled("Category", self.category), 1, 0)
        grid.addWidget(labeled("Application fee", self.fee), 1, 1)
        grid.addWidget(labeled("Validity period", self.validity), 2, 0)
        grid.addWidget(labeled("Processing time", self.days), 2, 1)
        lay.addLayout(grid)
        lay.addWidget(labeled("Required documents", self.docs))
        lay.addWidget(labeled("Description", self.desc))
        lay.addWidget(self.active)
        self.error = label("", "error")
        lay.addWidget(self.error)

        row = QHBoxLayout()
        row.addStretch()
        cancel = button("Cancel")
        cancel.clicked.connect(self.reject)
        save = button("Save", "primary")
        save.clicked.connect(self._save)
        row.addWidget(cancel)
        row.addWidget(save)
        lay.addLayout(row)

    def _save(self):
        if not self.code.text().strip() or not self.name.text().strip():
            self.error.setText("Code and name are required.")
            return
        self.accept()

    def get_data(self) -> dict:
        return {
            "code": self.code.text().strip().upper(), "name": self.name.text().strip(),
            "category": self.category.currentText(), "fee": self.fee.value(),
            "validity": self.validity.value(), "days": self.days.value(),
            "active": self.active.isChecked(), "desc": self.desc.toPlainText().strip(),
            "docs": [d.strip() for d in self.docs.toPlainText().splitlines() if d.strip()],
        }
