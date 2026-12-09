"""DPLMS - Digital Permit & License Management System (PyQt6 desktop GUI, frontend only).

Run:  python main.py
"""
import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from db.database import DatabaseError, test_connection
from db.session import Session

from ui.branding import app_icon
from ui.login_window import LoginWindow
from ui.main_window import MainWindow
from ui.theme import build_stylesheet


class AppController:
    """Switches between the login window and the main window."""

    def __init__(self):
        self.login = LoginWindow()
        self.main = None
        self.login.login_successful.connect(self.open_main)

    def start(self):
        self.login.show()

    def open_main(self, role: str, name: str):
        self.main = MainWindow(role, name)
        self.main.logout_requested.connect(self.logout)
        self.main.show()
        self.login.hide()

    def logout(self):
        Session.clear()
        self.login.reset()
        self.login.show()
        if self.main:
            self.main.close()
            self.main = None


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("DPLMS")
    app.setWindowIcon(app_icon())
    app.setStyleSheet(build_stylesheet())
    try:
        test_connection()
    except DatabaseError as exc:
        QMessageBox.critical(None, "Database connection failed", str(exc))
        sys.exit(1)
    controller = AppController()
    controller.start()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
