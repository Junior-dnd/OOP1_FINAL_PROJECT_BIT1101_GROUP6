"""Main application window: sidebar + top bar + stacked pages (role-aware)."""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from db import applicant_service
from db.database import DatabaseError
from db.session import Session

from . import admin_pages as admin
from . import applicant_pages as app
from .components import label, scrollable
from .branding import LOGO_MARK, LogoCard
from .icons import NAV_ICON_SIZE, icon_pixmap, nav_icon
from .theme import PRIMARY


class MainWindow(QMainWindow):
    logout_requested = pyqtSignal()

    def __init__(self, role: str, name: str):
        super().__init__()
        self.role = role
        self.user_name = name
        self.setWindowTitle("DPLMS - Digital Permit & License Management System")
        self.resize(1360, 820)
        self.setMinimumSize(1120, 700)

        self.pages: dict[str, QWidget] = {}
        self.titles: dict[str, str] = {}
        self.nav_buttons: dict[str, QPushButton] = {}

        root = QWidget()
        self.setCentralWidget(root)
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        nav_items = self._build_pages()
        row.addWidget(self._build_sidebar(nav_items))

        right = QVBoxLayout()
        right.setSpacing(0)
        right.addWidget(self._build_topbar())
        self.stack = QStackedWidget()
        for key, page in self.pages.items():
            self.stack.addWidget(scrollable(page))
        right.addWidget(self.stack, 1)
        row.addLayout(right, 1)

        self.navigate(nav_items[0][0])

    # ------------------------------------------------------------------ pages
    def _build_pages(self):
        """Returns [(key, icon, title)] and fills self.pages in the same order."""
        if self.role == "admin":
            items = [
                ("dashboard", "dashboard", "Dashboard", admin.AdminDashboard(self.navigate)),
                ("review", "review", "Review Applications", admin.ReviewApplicationsPage()),
                ("types", "folder", "Permit Types", admin.PermitTypesPage()),
                ("licenses", "license", "Issued Licenses", admin.IssuedLicensesPage()),
                ("applicants", "users", "Applicants", admin.ApplicantsPage()),
                ("reports", "chart", "Reports", admin.ReportsPage()),
                ("audit", "shield", "Audit Log", admin.AuditLogPage()),
            ]
        else:
            items = [
                ("dashboard", "dashboard", "Dashboard", app.ApplicantDashboard(self.user_name, self.navigate)),
                ("applications", "document", "My Applications", app.MyApplicationsPage(self.navigate)),
                ("new", "plus", "New Application", app.NewApplicationPage(self.navigate)),
                ("licenses", "license", "My Licenses", app.MyLicensesPage(self.navigate)),
                ("payments", "card", "Payments", app.PaymentsPage()),
                ("notifications", "bell", "Notifications", app.NotificationsPage(self.update_bell)),
                ("profile", "user", "My Profile", app.ProfilePage()),
            ]
        for key, _icon, title, page in items:
            self.pages[key] = page
            self.titles[key] = title
        return [(k, i, t) for k, i, t, _ in items]

    # ---------------------------------------------------------------- sidebar
    def _build_sidebar(self, items) -> QFrame:
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(250)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(0, 22, 0, 18)
        lay.setSpacing(2)

        brand = QVBoxLayout()
        brand.setContentsMargins(22, 0, 22, 18)
        brand.setSpacing(0)
        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        brand_row.addWidget(LogoCard(LOGO_MARK, 34, 4))
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(label("DPLMS", "brand"))
        names.addWidget(label("Permit & License Management", "brandSub"))
        brand_row.addLayout(names)
        brand_row.addStretch()
        brand.addLayout(brand_row)
        lay.addLayout(brand)

        group = QButtonGroup(self)
        group.setExclusive(True)
        for key, icon, title in items:
            btn = QPushButton("   " + title)
            btn.setObjectName("nav")
            btn.setIcon(nav_icon(icon))
            btn.setIconSize(NAV_ICON_SIZE)
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, k=key: self.navigate(k))
            group.addButton(btn)
            self.nav_buttons[key] = btn
            lay.addWidget(btn)

        lay.addStretch()

        user = QFrame()
        user.setObjectName("sideUser")
        ul = QVBoxLayout(user)
        ul.setContentsMargins(14, 10, 14, 10)
        ul.setSpacing(0)
        ul.addWidget(label(self.user_name))
        role_lbl = label("Licensing Officer" if self.role == "admin" else "Applicant", "brandSub")
        ul.addWidget(role_lbl)
        wrap = QVBoxLayout()
        wrap.setContentsMargins(16, 0, 16, 0)
        wrap.addWidget(user)
        lay.addLayout(wrap)
        lay.addSpacing(8)

        out = QPushButton("   Sign out")
        out.setObjectName("logout")
        out.setIcon(QIcon(icon_pixmap("logout", "#FFFFFF", 18)))
        out.setCursor(Qt.CursorShape.PointingHandCursor)
        out.clicked.connect(self.logout_requested.emit)
        wrap2 = QVBoxLayout()
        wrap2.setContentsMargins(16, 0, 16, 0)
        wrap2.addWidget(out)
        lay.addLayout(wrap2)
        return side

    # ----------------------------------------------------------------- topbar
    def _build_topbar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("topbar")
        bar.setFixedHeight(66)
        row = QHBoxLayout(bar)
        row.setContentsMargins(28, 0, 28, 0)
        row.setSpacing(14)
        self.page_title = label("", "h2")
        row.addWidget(self.page_title)
        row.addStretch()
        search = QLineEdit()
        search.setPlaceholderText("Search…")
        search.setFixedWidth(280)
        row.addWidget(search)

        bell = QPushButton("")
        self.bell = bell
        bell.setObjectName("bell")
        bell.setIcon(QIcon(icon_pixmap("bell", PRIMARY, 18)))
        bell.setCursor(Qt.CursorShape.PointingHandCursor)
        bell.clicked.connect(lambda: self.navigate("notifications" if self.role == "applicant" else "review"))
        row.addWidget(bell)

        initials = "".join(p[0] for p in self.user_name.split()[:2]).upper()
        avatar = QLabel(initials)
        avatar.setObjectName("avatar")
        avatar.setFixedSize(36, 36)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(avatar)
        return bar

    # ------------------------------------------------------------- navigation
    def navigate(self, key: str) -> None:
        if key not in self.pages:
            return
        page = self.pages[key]
        if hasattr(page, "refresh"):
            page.refresh()                    # always show fresh data from the database
        index = list(self.pages).index(key)
        self.stack.setCurrentIndex(index)
        self.page_title.setText(self.titles[key])
        if key in self.nav_buttons:
            self.nav_buttons[key].setChecked(True)
        if self.role == "applicant":
            self.update_bell()

    def update_bell(self) -> None:
        """Show the number of unread notifications next to the bell."""
        try:
            unread = applicant_service.unread_count(Session.user_id)
        except DatabaseError:
            return
        self.bell.setText(f" {unread}" if unread else "")
