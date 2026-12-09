"""Application logo (loaded from ui/assets)."""
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout

ASSETS = Path(__file__).resolve().parent / "assets"
LOGO_FULL = ASSETS / "logo.png"        # emblem + name + tagline
LOGO_MARK = ASSETS / "logo_mark.png"   # emblem only


def app_icon() -> QIcon:
    return QIcon(str(LOGO_MARK))


class LogoCard(QFrame):
    """The logo on a white rounded card (the logo has dark greens, so it needs a light background)."""

    def __init__(self, image: Path, width: int, padding: int = 12):
        super().__init__()
        self.setObjectName("logoCard")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(padding, padding, padding, padding)
        pix = QPixmap(str(image)).scaledToWidth(width * 2, Qt.TransformationMode.SmoothTransformation)
        pix.setDevicePixelRatio(2)
        lbl = QLabel()
        lbl.setPixmap(pix)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(lbl)
