"""Login window - first screen of the DPLMS desktop GUI."""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox, QFrame, QHBoxLayout, QLineEdit, QMainWindow, QVBoxLayout, QWidget,
)

from db import auth_service
from db.database import DatabaseError
from db.session import Session
from .components import button, label, labeled
from .dialogs import ChangePasswordDialog, RegisterDialog
from .branding import LOGO_FULL, LogoCard


class LoginWindow(QMainWindow):
    # role ("applicant" | "admin"), display name
    login_successful = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("DPLMS - Sign In")
        self.resize(1000, 640)
        self.setMinimumSize(900, 600)

        root = QWidget()
        self.setCentralWidget(root)
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self._build_hero(), 5)
        strip = QFrame()
        strip.setObjectName("goldStrip")
        strip.setFixedWidth(6)
        row.addWidget(strip)
        row.addWidget(self._build_form(), 6)

    # ------------------------------------------------------------------ hero
    def _build_hero(self) -> QFrame:
        hero = QFrame()
        hero.setObjectName("hero")
        lay = QVBoxLayout(hero)
        lay.setContentsMargins(52, 40, 52, 40)
        lay.setSpacing(10)
        lay.addStretch()

        lay.addWidget(LogoCard(LOGO_FULL, 320, 16), 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(26)

        for text in (
            "Apply for permits and licenses online",
            "Track every application in real time",
            "Pay fees securely with mobile money",
        ):
            item = label(f"<span style='color:#C9A227;'>&#9679;</span>&nbsp;&nbsp;&nbsp;{text}")
            item.setStyleSheet("font-size:14px; color:white; background:transparent; padding:4px 0;")
            lay.addWidget(item)

        lay.addStretch()
        return hero

    # ------------------------------------------------------------------ form
    def _build_form(self) -> QWidget:
        side = QWidget()
        side.setObjectName("page")
        outer = QVBoxLayout(side)
        outer.setContentsMargins(40, 0, 40, 0)
        outer.addStretch()

        form = QWidget()
        form.setMaximumWidth(400)
        lay = QVBoxLayout(form)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)
        lay.addWidget(label("Welcome back", "h1"))
        lay.addWidget(label("Sign in to continue to your account.", "muted"))

        self.email = QLineEdit()
        self.email.setPlaceholderText("Email or username")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.returnPressed.connect(self._sign_in)
        lay.addWidget(labeled("Email / Username", self.email))
        lay.addWidget(labeled("Password", self.password))

        opts = QHBoxLayout()
        self.show_pw = QCheckBox("Show password")
        self.show_pw.toggled.connect(
            lambda on: self.password.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
        opts.addWidget(self.show_pw)
        opts.addStretch()
        forgot = button("Forgot password?", "ghost")
        opts.addWidget(forgot)
        lay.addLayout(opts)

        self.error = label("", "error")
        lay.addWidget(self.error)

        sign_in = button("Sign In", "primary")
        sign_in.setMinimumHeight(42)
        sign_in.clicked.connect(self._sign_in)
        lay.addWidget(sign_in)

        reg_row = QHBoxLayout()
        reg_row.addStretch()
        reg_row.addWidget(label("New applicant?", "muted"))
        create = button("Create an account", "ghost")
        create.clicked.connect(lambda: RegisterDialog(self).exec())
        reg_row.addWidget(create)
        reg_row.addStretch()
        lay.addLayout(reg_row)


        outer.addWidget(form, 0, Qt.AlignmentFlag.AlignHCenter)
        outer.addStretch()
        return side

    # ----------------------------------------------------------------- actions
    def _sign_in(self):
        login_name, password = self.email.text().strip(), self.password.text()
        if not login_name or not password:
            self.error.setText("Please enter your email/username and password.")
            return
        try:
            user = auth_service.login(login_name, password)
        except DatabaseError as exc:
            self.error.setText(str(exc))
            return
        if user is None:
            self.error.setText("Incorrect login details, or the account is locked.")
            return

        if user["must_change_password"]:
            dialog = ChangePasswordDialog(user["user_id"], password, self)
            if not dialog.exec():
                self.error.setText("You must set a new password to continue.")
                return

        self.error.setText("")
        Session.start(user)
        role = "admin" if Session.is_staff() else "applicant"
        self.login_successful.emit(role, user["full_name"])

    def reset(self):
        self.email.clear()
        self.password.clear()
        self.error.setText("")
        self.show_pw.setChecked(False)
