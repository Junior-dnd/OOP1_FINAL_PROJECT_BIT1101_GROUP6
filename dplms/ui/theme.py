"""Global theme for the DPLMS desktop GUI (Sierra Leone green & gold)."""
from string import Template

PRIMARY = "#0F5132"
PRIMARY_LIGHT = "#1B7A4B"
PRIMARY_DARK = "#0A3A24"
GOLD = "#C9A227"
GOLD_SOFT = "#F7EDC6"
BG = "#F3F6F4"
BORDER = "#E1E7E3"
TEXT = "#1F2D26"
MUTED = "#6B7A72"
DANGER = "#C0392B"
TINT_GREEN = "#DCEFE4"

_QSS = Template("""
* { font-family: "Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif; font-size: 13px; color: $TEXT; }
QMainWindow, QDialog, QWidget#page { background: $BG; }
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }

/* ---------- cards ---------- */
QFrame#card { background: white; border: 1px solid $BORDER; border-radius: 12px; }
QFrame#card QLabel { background: transparent; }

/* ---------- typography ---------- */
QLabel#h1 { font-size: 22px; font-weight: 700; }
QLabel#h2 { font-size: 15px; font-weight: 700; }
QLabel#muted { color: $MUTED; }
QLabel#small { color: $MUTED; font-size: 11px; }
QLabel#statValue { font-size: 26px; font-weight: 700; }
QLabel#error { color: $DANGER; font-size: 12px; font-weight: 600; }
QLabel#fieldLabel { font-size: 12px; font-weight: 600; color: $MUTED; }

/* ---------- sidebar ---------- */
QFrame#sidebar { background: $PRIMARY; }
QFrame#sidebar QLabel { color: white; background: transparent; }
QLabel#brand { font-size: 19px; font-weight: 800; letter-spacing: 1px; }
QLabel#brandSub { color: #BFD9CB; font-size: 10px; }
QPushButton#nav { color: #D6E8DE; background: transparent; text-align: left; padding: 12px 18px;
    border: none; border-left: 4px solid transparent; border-radius: 0; font-weight: 500; }
QPushButton#nav:hover { background: rgba(255,255,255,0.08); }
QPushButton#nav:checked { background: rgba(255,255,255,0.14); color: white; border-left: 4px solid $GOLD; font-weight: 700; }
QPushButton#logout { color: white; background: rgba(255,255,255,0.10); border: none; padding: 10px; border-radius: 8px; }
QPushButton#logout:hover { background: rgba(255,255,255,0.20); }
QFrame#sideUser { background: rgba(0,0,0,0.18); border-radius: 10px; }

/* ---------- top bar ---------- */
QFrame#topbar { background: white; border: none; border-bottom: 1px solid $BORDER; }
QLabel#avatar { background: $GOLD; color: white; border-radius: 18px; font-weight: 700; }
QPushButton#bell { border: 1px solid $BORDER; border-radius: 18px; padding: 6px 12px; background: white; }

/* ---------- buttons ---------- */
QPushButton { background: white; border: 1px solid $BORDER; border-radius: 8px; padding: 8px 16px; font-weight: 600; }
QPushButton:hover { background: #EEF3F0; }
QPushButton:disabled { color: #A5B0AA; background: #F1F4F2; }
QPushButton[variant="primary"] { background: $PRIMARY; color: white; border: none; }
QPushButton[variant="primary"]:hover { background: $PRIMARY_LIGHT; }
QPushButton[variant="gold"] { background: $GOLD; color: white; border: none; }
QPushButton[variant="gold"]:hover { background: #B8921F; }
QPushButton[variant="danger"] { background: $DANGER; color: white; border: none; }
QPushButton[variant="danger"]:hover { background: #A93226; }
QPushButton[variant="ghost"] { background: transparent; border: none; color: $PRIMARY; padding: 4px 8px; }
QPushButton[variant="ghost"]:hover { background: $TINT_GREEN; }
QPushButton[variant="seg"] { border-radius: 8px; background: #EEF3F0; border: 1px solid $BORDER; padding: 9px 12px; }
QPushButton[variant="seg"]:checked { background: $PRIMARY; color: white; border: 1px solid $PRIMARY; }

/* ---------- inputs ---------- */
QLineEdit, QComboBox, QTextEdit, QPlainTextEdit, QDateEdit, QSpinBox, QDoubleSpinBox {
    background: white; border: 1px solid $BORDER; border-radius: 8px; padding: 8px 10px;
    selection-background-color: $PRIMARY_LIGHT; selection-color: white; }
QLineEdit:focus, QComboBox:focus, QTextEdit:focus, QPlainTextEdit:focus, QDateEdit:focus { border: 1px solid $PRIMARY_LIGHT; }
QComboBox::drop-down, QDateEdit::drop-down { border: none; width: 26px; }
QComboBox QAbstractItemView { background: white; border: 1px solid $BORDER; selection-background-color: $TINT_GREEN;
    selection-color: $TEXT; outline: 0; padding: 4px; }
QCheckBox { spacing: 8px; background: transparent; }
QRadioButton { spacing: 8px; background: transparent; }

/* ---------- tables & lists ---------- */
QTableWidget { background: white; border: none; alternate-background-color: #F8FAF9; selection-background-color: $TINT_GREEN;
    selection-color: $TEXT; outline: 0; }
QTableWidget::item { padding: 6px 8px; border: none; }
QHeaderView::section { background: #EEF3F0; border: none; padding: 10px 8px; font-weight: 700; color: $MUTED; }
QListWidget { background: white; border: none; outline: 0; }
QListWidget::item { padding: 10px 12px; border-bottom: 1px solid $BORDER; }
QListWidget::item:selected { background: $TINT_GREEN; color: $TEXT; }
QListWidget#plain { background: transparent; }
QListWidget#plain::item { padding: 0; border: none; }
QListWidget#plain::item:selected { background: transparent; }

/* ---------- scrollbars ---------- */
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #C9D3CD; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: #C9D3CD; border-radius: 4px; min-width: 30px; }

/* ---------- badges ---------- */
QLabel#badge { padding: 3px 12px; border-radius: 11px; font-size: 11px; font-weight: 700; background: #E6ECE8; color: #55645B; }
QLabel#badge[tone="success"] { background: #DCEFE4; color: #136B3D; }
QLabel#badge[tone="warning"] { background: $GOLD_SOFT; color: #8A6D0B; }
QLabel#badge[tone="danger"]  { background: #F8DEDA; color: #A93226; }
QLabel#badge[tone="info"]    { background: #DDEBF7; color: #1F5F99; }

/* ---------- stepper ---------- */
QLabel#step { padding: 8px 16px; border-radius: 16px; background: #E6ECE8; color: $MUTED; font-weight: 600; }
QLabel#step[state="active"] { background: $PRIMARY; color: white; }
QLabel#step[state="done"] { background: $TINT_GREEN; color: $PRIMARY; }

/* ---------- misc ---------- */
QProgressBar { background: #E6ECE8; border: none; border-radius: 4px; max-height: 8px; min-height: 8px; }
QProgressBar::chunk { background: $GOLD; border-radius: 4px; }
QFrame#divider { background: $BORDER; max-height: 1px; min-height: 1px; border: none; }
QFrame#hero { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 $PRIMARY, stop:1 $PRIMARY_DARK); }
QFrame#goldStrip { background: $GOLD; }
QFrame#logoCard { background: white; border-radius: 16px; }
QFrame#logoCard QLabel { background: transparent; }
QFrame#certificate { background: #FFFDF5; border: 3px double $GOLD; border-radius: 6px; }
QFrame#certificate QLabel { background: transparent; }
QToolTip { background: $PRIMARY_DARK; color: white; border: none; padding: 6px; }
QSplitter::handle { background: transparent; width: 8px; }
""")


def build_stylesheet() -> str:
    return _QSS.substitute(
        PRIMARY=PRIMARY, PRIMARY_LIGHT=PRIMARY_LIGHT, PRIMARY_DARK=PRIMARY_DARK, GOLD=GOLD,
        GOLD_SOFT=GOLD_SOFT, BG=BG, BORDER=BORDER, TEXT=TEXT, MUTED=MUTED, DANGER=DANGER,
        TINT_GREEN=TINT_GREEN,
    )
