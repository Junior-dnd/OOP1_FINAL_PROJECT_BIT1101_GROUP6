"""Reusable widgets shared by every window and page."""
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QAbstractItemView, QFrame, QHBoxLayout, QHeaderView, QLabel, QPushButton, QScrollArea,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .icons import icon_pixmap
from .theme import GOLD, PRIMARY, TINT_GREEN

TONES = {
    "success": {"Approved", "Active", "Paid", "Issued", "Verified", "Completed"},
    "warning": {"Pending", "Under Review", "Unpaid", "Expiring Soon", "Processing", "Suspended"},
    "danger": {"Rejected", "Revoked", "Expired", "Overdue", "Failed"},
    "info": {"Info Requested", "Submitted", "Renewal Due"},
}


def tone_for(text: str) -> str:
    for tone, names in TONES.items():
        if text in names:
            return tone
    return "neutral"


def repolish(widget: QWidget) -> None:
    """Re-apply the stylesheet after a dynamic property changed."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


# ----------------------------------------------------------------- basic helpers
def label(text: str = "", name: str | None = None, wrap: bool = False) -> QLabel:
    lbl = QLabel(text)
    if name:
        lbl.setObjectName(name)
    lbl.setWordWrap(wrap)
    return lbl


def button(text: str, variant: str | None = None) -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    if variant:
        btn.setProperty("variant", variant)
    return btn


def labeled(text: str, widget: QWidget) -> QWidget:
    """A small caption above an input widget."""
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(5)
    lay.addWidget(label(text, "fieldLabel"))
    lay.addWidget(widget)
    return box


def fmt_date(value) -> str:
    """12 Nov 2026 (accepts date, datetime or None)."""
    return value.strftime("%d %b %Y") if value else "-"


def time_ago(moment) -> str:
    """Friendly time for notifications."""
    from datetime import datetime
    now = datetime.now(moment.tzinfo)
    days = (now.date() - moment.date()).days
    if days == 0:
        return "Today " + moment.strftime("%H:%M")
    if days == 1:
        return "Yesterday"
    return moment.strftime("%d %b %Y")


def clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().deleteLater()
        elif item.layout():
            clear_layout(item.layout())


def divider() -> QFrame:
    line = QFrame()
    line.setObjectName("divider")
    line.setFrameShape(QFrame.Shape.HLine)
    return line


def scrollable(widget: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setWidget(widget)
    return area


class Card(QFrame):
    """White rounded container."""

    def __init__(self, parent=None, margins=(20, 18, 20, 18), spacing=12):
        super().__init__(parent)
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(*margins)
        self.body.setSpacing(spacing)

    def add_title(self, title: str, action: QPushButton | None = None) -> None:
        row = QHBoxLayout()
        row.addWidget(label(title, "h2"))
        row.addStretch()
        if action:
            row.addWidget(action)
        self.body.addLayout(row)


class PageHeader(QWidget):
    def __init__(self, title: str, subtitle: str = "", *actions: QWidget):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(label(title, "h1"))
        if subtitle:
            col.addWidget(label(subtitle, "muted"))
        row.addLayout(col)
        row.addStretch()
        for a in actions:
            row.addWidget(a)


class StatCard(Card):
    def __init__(self, icon: str, title: str, value: str, hint: str = "", tint: str = TINT_GREEN):
        super().__init__(margins=(18, 16, 18, 16))
        row = QHBoxLayout()
        row.setSpacing(14)
        self.body.addLayout(row)
        ic = QLabel()
        ic.setPixmap(icon_pixmap(icon, PRIMARY, 26))
        ic.setFixedSize(48, 48)
        ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ic.setStyleSheet(f"background:{tint}; border-radius:12px;")
        row.addWidget(ic)
        col = QVBoxLayout()
        col.setSpacing(0)
        col.addWidget(label(title, "muted"))
        self.value_label = label(value, "statValue")
        col.addWidget(self.value_label)
        self.hint_label = label(hint, "small")
        col.addWidget(self.hint_label)
        row.addLayout(col)
        row.addStretch()


class StatusBadge(QLabel):
    def __init__(self, text: str = ""):
        super().__init__()
        self.setObjectName("badge")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_status(text)

    def set_status(self, text: str) -> None:
        self.setText(text)
        self.setProperty("tone", tone_for(text))
        repolish(self)


def badge_cell(text: str) -> QWidget:
    holder = QWidget()
    lay = QHBoxLayout(holder)
    lay.setContentsMargins(8, 0, 8, 0)
    lay.addWidget(StatusBadge(text), 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    lay.addStretch()
    return holder


# ----------------------------------------------------------------------- tables
def make_table(headers: list[str], row_height: int = 48) -> QTableWidget:
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(row_height)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setAlternatingRowColors(True)
    t.setShowGrid(False)
    t.setFrameShape(QFrame.Shape.NoFrame)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    t.horizontalHeader().setHighlightSections(False)
    t.setMinimumHeight(260)
    return t


def fill_table(table: QTableWidget, rows, status_cols=()) -> None:
    table.clearContents()
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            if c in status_cols:
                # The badge widget draws the text; keep the cell itself empty so nothing shows behind it.
                item = QTableWidgetItem("")
                item.setData(Qt.ItemDataRole.UserRole, str(value))
                table.setItem(r, c, item)
                table.setCellWidget(r, c, badge_cell(str(value)))
            else:
                table.setItem(r, c, QTableWidgetItem(str(value)))


def cell_text(table: QTableWidget, row: int, col: int) -> str:
    """Text of a cell; status badge cells keep their value in UserRole."""
    item = table.item(row, col)
    if item is None:
        return ""
    value = item.data(Qt.ItemDataRole.UserRole)
    return str(value) if value is not None else item.text()


def apply_filter(table: QTableWidget, text: str = "", status_col: int | None = None, status: str = "All") -> None:
    """Pure-UI search/filter: hides rows that don't match (no data logic involved)."""
    text = text.strip().lower()
    for r in range(table.rowCount()):
        cells = [cell_text(table, r, c) for c in range(table.columnCount())]
        match = not text or text in " ".join(cells).lower()
        if match and status_col is not None and status != "All":
            match = cells[status_col] == status
        table.setRowHidden(r, not match)


def selected_row(table: QTableWidget) -> int:
    rows = table.selectionModel().selectedRows()
    return rows[0].row() if rows else -1


# ----------------------------------------------------------------------- charts
class BarChart(QWidget):
    """Lightweight painted bar chart (no extra Qt modules needed)."""

    def __init__(self, data=None, color: str = PRIMARY, unit: str = ""):
        super().__init__()
        self.data = data or []
        self.color = QColor(color)
        self.unit = unit
        self.setMinimumHeight(230)

    def set_data(self, data) -> None:
        self.data = data
        self.update()

    def paintEvent(self, _event):
        if not self.data:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        left, right, top, bottom = 44, 10, 10, 28
        plot_h = h - top - bottom
        peak = max(v for _, v in self.data) * 1.15 or 1
        font = QFont(self.font())
        font.setPointSize(8)
        p.setFont(font)
        for i in range(5):
            y = top + plot_h * i / 4
            p.setPen(QPen(QColor("#E3E8E5"), 1))
            p.drawLine(int(left), int(y), int(w - right), int(y))
            p.setPen(QColor("#6B7A72"))
            p.drawText(QRectF(0, y - 8, left - 6, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       f"{peak * (4 - i) / 4:.0f}{self.unit}")
        slot = (w - left - right) / len(self.data)
        bar_w = slot * 0.45
        p.setPen(Qt.PenStyle.NoPen)
        for i, (name, value) in enumerate(self.data):
            x = left + slot * i + (slot - bar_w) / 2
            bar_h = plot_h * value / peak
            p.setBrush(QColor(GOLD) if i == len(self.data) - 1 else self.color)
            p.drawRoundedRect(QRectF(x, top + plot_h - bar_h, bar_w, bar_h), 5, 5)
            p.setPen(QColor("#6B7A72"))
            p.drawText(QRectF(x - 10, h - bottom + 4, bar_w + 20, 18), Qt.AlignmentFlag.AlignCenter, name)
            p.setPen(Qt.PenStyle.NoPen)
        p.end()
