"""Hand-drawn vector icons and the DPLMS logo mark (no image files needed)."""
from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QWidget

from .theme import GOLD

P = QPointF


def _path(start, *segments, close=False) -> QPainterPath:
    path = QPainterPath()
    path.moveTo(*start)
    for seg in segments:
        if len(seg) == 2:
            path.lineTo(*seg)
        else:
            path.cubicTo(*seg)
    if close:
        path.closeSubpath()
    return path


def _draw(p: QPainter, name: str) -> None:
    """All icons are drawn on a 24x24 grid."""
    L = lambda x1, y1, x2, y2: p.drawLine(P(x1, y1), P(x2, y2))
    R = lambda x, y, w, h, r=2: p.drawRoundedRect(QRectF(x, y, w, h), r, r)
    E = lambda x, y, r: p.drawEllipse(P(x, y), r, r)

    if name == "dashboard":
        for x, y in ((3, 3), (13.5, 3), (3, 13.5), (13.5, 13.5)):
            R(x, y, 7.5, 7.5)
    elif name == "document":
        p.drawPath(_path((6, 3), (14, 3), (19, 8), (19, 21), (6, 21), close=True))
        L(14, 3, 14, 8); L(14, 8, 19, 8); L(9, 13, 16, 13); L(9, 17, 16, 17)
    elif name == "plus":
        L(12, 5, 12, 19); L(5, 12, 19, 12)
    elif name == "license":
        R(2.5, 5, 19, 14, 2.5); E(8.5, 11, 2); L(5.5, 16.5, 11.5, 16.5); L(14, 10, 19, 10); L(14, 14, 19, 14)
    elif name == "card":
        R(2.5, 5, 19, 14, 2.5); L(2.5, 10, 21.5, 10); L(6, 15, 10, 15)
    elif name == "bell":
        p.drawPath(_path((5, 17), (6.5, 15.5), (6.5, 11), (6.5, 7.5, 9, 5, 12, 5), (15, 5, 17.5, 7.5, 17.5, 11),
                         (17.5, 15.5), (19, 17), close=True))
        L(10, 20, 14, 20)
    elif name == "user":
        E(12, 8, 3.5)
        p.drawPath(_path((5, 20), (5, 15.5, 8, 14, 12, 14), (16, 14, 19, 15.5, 19, 20)))
    elif name == "users":
        E(9, 8.5, 3)
        p.drawPath(_path((3, 19), (3, 15, 5.5, 13.5, 9, 13.5), (12.5, 13.5, 15, 15, 15, 19)))
        E(16.5, 9, 2.5)
        p.drawPath(_path((17, 13.8), (19.5, 14, 21, 15.5, 21, 19)))
    elif name == "review":
        R(5, 4.5, 14, 16.5); R(9, 2.5, 6, 4, 1.2); L(8.5, 13, 11, 15.5); L(11, 15.5, 15.5, 10.5)
    elif name == "folder":
        p.drawPath(_path((3, 6.5), (9, 6.5), (11, 9), (21, 9), (21, 19), (3, 19), close=True))
    elif name == "chart":
        R(4, 12, 4, 8, 1); R(10, 5, 4, 15, 1); R(16, 9, 4, 11, 1)
    elif name == "shield":
        p.drawPath(_path((12, 3), (20, 6), (20, 12), (20, 16.5, 16.5, 19.5, 12, 21), (7.5, 19.5, 4, 16.5, 4, 12),
                         (4, 6), close=True))
        L(8.5, 12, 11, 14.5); L(11, 14.5, 15.5, 9.5)
    elif name == "clock":
        E(12, 12, 9); L(12, 7, 12, 12); L(12, 12, 15.5, 14)
    elif name == "check":
        E(12, 12, 9); L(8, 12.5, 11, 15.5); L(11, 15.5, 16, 9)
    elif name == "alert":
        p.drawPath(_path((12, 3.5), (21.5, 20), (2.5, 20), close=True))
        L(12, 9.5, 12, 14); E(12, 17, 0.4)
    elif name == "inbox":
        p.drawPath(_path((3, 13), (6.5, 5), (17.5, 5), (21, 13), (21, 19), (3, 19), close=True))
        L(3, 13, 8.5, 13); L(8.5, 13, 9.5, 15.5); L(9.5, 15.5, 14.5, 15.5); L(14.5, 15.5, 15.5, 13); L(15.5, 13, 21, 13)
    elif name == "coin":
        E(12, 12, 9); E(12, 12, 4.5)
    elif name == "logout":
        p.drawPath(_path((10, 4), (5, 4), (5, 20), (10, 20)))
        L(10, 12, 20, 12); L(16.5, 8.5, 20, 12); L(20, 12, 16.5, 15.5)
    elif name == "search":
        E(10.5, 10.5, 6.5); L(15.5, 15.5, 20.5, 20.5)


def icon_pixmap(name: str, color: str = "#FFFFFF", size: int = 20) -> QPixmap:
    ratio = 2
    pix = QPixmap(size * ratio, size * ratio)
    pix.setDevicePixelRatio(ratio)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 24, size / 24)
    p.setPen(QPen(QColor(color), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    _draw(p, name)
    p.end()
    return pix


def nav_icon(name: str, size: int = 20) -> QIcon:
    """Sidebar icon: soft green-white normally, pure white when the button is checked."""
    icon = QIcon()
    icon.addPixmap(icon_pixmap(name, "#BFD9CB", size), QIcon.Mode.Normal, QIcon.State.Off)
    icon.addPixmap(icon_pixmap(name, "#FFFFFF", size), QIcon.Mode.Normal, QIcon.State.On)
    return icon


NAV_ICON_SIZE = QSize(20, 20)


class LogoMark(QWidget):
    """DPLMS logo: gold-rimmed green shield holding a verified document."""

    def __init__(self, size: int = 64):
        super().__init__()
        self.setFixedSize(size, size)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        s = self.width() / 100
        p.scale(s, s)

        shield = _path((50, 5), (88, 18), (88, 47), (88, 71, 71, 87, 50, 95), (29, 87, 12, 71, 12, 47), (12, 18),
                       close=True)
        grad = QLinearGradient(0, 0, 0, 100)
        grad.setColorAt(0, QColor("#1E8A57"))
        grad.setColorAt(1, QColor("#0A3A24"))
        p.setBrush(QBrush(grad))
        p.setPen(QPen(QColor(GOLD), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPath(shield)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("white"))
        p.drawPath(_path((35, 27), (56, 27), (66, 37), (66, 69), (35, 69), close=True))
        p.setBrush(QColor("#D5DED9"))
        p.drawPath(_path((56, 27), (66, 37), (56, 37), close=True))

        p.setPen(QPen(QColor("#C5D0CA"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(P(41, 43), P(52, 43))
        p.drawLine(P(41, 49), P(60, 49))
        p.setPen(QPen(QColor(GOLD), 5.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawLine(P(42, 60), P(48, 65))
        p.drawLine(P(48, 65), P(60, 54))
        p.end()
