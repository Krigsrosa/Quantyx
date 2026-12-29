"""Modern HiDPI vector icons rendered via QPainter for the Quantyx Home Page hub cards."""
from __future__ import annotations

from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import (
    QPixmap, QPainter, QColor, QPen, QBrush, QLinearGradient, QPainterPath,
)


def _make_canvas(size: int = 64, dpr: float = 2.0) -> tuple[QPixmap, QPainter]:
    px = int(size * dpr)
    pm = QPixmap(px, px)
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    return pm, p


def _draw_badge(p: QPainter, size: int, color_hex: str, is_dark: bool):
    base = QColor(color_hex)
    top = QColor(base)
    bot = QColor(base).darker(122)
    top.setAlpha(48 if is_dark else 32)
    bot.setAlpha(85 if is_dark else 58)
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, top)
    grad.setColorAt(1.0, bot)
    p.setBrush(QBrush(grad))
    border = QColor(base)
    border.setAlpha(120 if is_dark else 85)
    p.setPen(QPen(border, 1.4))
    p.drawRoundedRect(QRectF(2.5, 2.5, size - 5.0, size - 5.0), 15.0, 15.0)


def make_hub_icon(kind: str, accent: str, size: int = 64, is_dark: bool = False) -> QPixmap:
    """Renders a crisp vector icon for one of: plots, ml, preprocessing, optimization, pivot, help."""
    pm, p = _make_canvas(size)
    _draw_badge(p, size, accent, is_dark)

    stroke = QColor(accent).lighter(135) if is_dark else QColor(accent).darker(115)
    fill_soft = QColor(stroke)
    fill_soft.setAlpha(60)
    pen = QPen(stroke, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)

    if kind == "plots":
        # Axes
        p.drawLine(QPointF(16, 17), QPointF(16, 47))
        p.drawLine(QPointF(16, 47), QPointF(48, 47))
        # Trend line
        p.setPen(QPen(stroke, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(20, 41), QPointF(46, 21))
        # Scatter dots
        p.setBrush(QBrush(stroke))
        p.setPen(Qt.PenStyle.NoPen)
        for x, y, r in ((22, 38, 3.0), (28, 31, 3.2), (33, 35, 2.7), (38, 25, 3.3), (44, 22, 3.0), (26, 41, 2.4)):
            p.drawEllipse(QPointF(x, y), r, r)

    elif kind == "ml":
        # Modern 3-layer neural network
        layers = [
            [(18, 22), (18, 32), (18, 42)],
            [(32, 18), (32, 32), (32, 46)],
            [(46, 25), (46, 39)],
        ]
        conn_col = QColor(stroke)
        conn_col.setAlpha(135)
        p.setPen(QPen(conn_col, 1.5))
        for a, b in zip(layers, layers[1:]):
            for x1, y1 in a:
                for x2, y2 in b:
                    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        p.setPen(QPen(stroke, 2.0))
        p.setBrush(QBrush(QColor("#2b2d30") if is_dark else QColor("#ffffff")))
        for layer in layers:
            for x, y in layer:
                p.drawEllipse(QPointF(x, y), 3.6, 3.6)

    elif kind == "preprocessing":
        # Stacked database cylinders + sparkle clean mark
        p.setBrush(QBrush(fill_soft))
        p.drawEllipse(QRectF(15, 16, 26, 8))
        for y in (24, 33, 42):
            path = QPainterPath()
            path.moveTo(15, y - 4)
            path.lineTo(15, y)
            path.arcTo(QRectF(15, y - 4, 26, 8), 180, 180)
            path.lineTo(41, y - 4)
            p.drawPath(path)
        # Sparkle / clean star on top-right
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(stroke))
        cx, cy = 47.0, 21.0
        star = QPainterPath()
        star.moveTo(cx, cy - 6.5)
        star.quadTo(cx, cy, cx + 6.5, cy)
        star.quadTo(cx, cy, cx, cy + 6.5)
        star.quadTo(cx, cy, cx - 6.5, cy)
        star.quadTo(cx, cy, cx, cy - 6.5)
        p.drawPath(star)

    elif kind == "optimization":
        # Convergence curve + optimal target ring
        p.drawLine(QPointF(15, 18), QPointF(15, 47))
        p.drawLine(QPointF(15, 47), QPointF(48, 47))
        curve = QPainterPath()
        curve.moveTo(18, 22)
        curve.cubicTo(24, 42, 32, 41, 45, 41)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(curve)
        # Target bullseye at optimum
        p.setPen(QPen(stroke, 2.0))
        p.drawEllipse(QPointF(43, 25), 7.0, 7.0)
        p.setBrush(QBrush(stroke))
        p.drawEllipse(QPointF(43, 25), 2.8, 2.8)

    elif kind == "pivot":
        # Pivot grid with highlighted header row/column & heatmap cell
        p.setBrush(QBrush(fill_soft))
        p.drawRoundedRect(QRectF(15, 16, 34, 9), 3.0, 3.0)
        p.drawRoundedRect(QRectF(15, 25, 11, 22), 2.0, 2.0)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(15, 16, 34, 31), 4.0, 4.0)
        p.drawLine(QPointF(26, 16), QPointF(26, 47))
        p.drawLine(QPointF(37, 16), QPointF(37, 47))
        p.drawLine(QPointF(15, 25), QPointF(49, 25))
        p.drawLine(QPointF(15, 36), QPointF(49, 36))
        # Highlighted summary cell
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(stroke))
        p.drawRoundedRect(QRectF(39, 38, 8, 7), 2.0, 2.0)

    elif kind == "help":
        # Open book / documentation guide
        p.setBrush(QBrush(fill_soft))
        left_page = QPainterPath()
        left_page.moveTo(32, 21)
        left_page.cubicTo(27, 18, 20, 18, 15, 20)
        left_page.lineTo(15, 44)
        left_page.cubicTo(20, 42, 27, 42, 32, 45)
        left_page.closeSubpath()
        p.drawPath(left_page)

        right_page = QPainterPath()
        right_page.moveTo(32, 21)
        right_page.cubicTo(37, 18, 44, 18, 49, 20)
        right_page.lineTo(49, 44)
        right_page.cubicTo(44, 42, 37, 42, 32, 45)
        right_page.closeSubpath()
        p.drawPath(right_page)

        # Text lines on pages
        p.setPen(QPen(stroke, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for y in (27, 33, 38):
            p.drawLine(QPointF(19, y), QPointF(28, y))
            p.drawLine(QPointF(36, y), QPointF(45, y))

    p.end()
    return pm
