"""Advanced axis item: number formats, tick rotation, minor ticks and explicit major step."""
from __future__ import annotations

import datetime
import math

import pyqtgraph as pg
from PyQt6.QtCore import QRectF, Qt

from plots.style.config import AxisConfig


class StyledAxisItem(pg.AxisItem):
    def __init__(self, orientation, decimals=2, **kwargs):
        super().__init__(orientation, **kwargs)
        self.decimals = decimals
        self.is_date = False            # set by the plot when X holds datetimes (epoch seconds)
        self.is_categorical = False     # set by the plot when ticks are category names
        self.tick_format = "fixed"
        self.date_format = "%Y-%m-%d"
        self.tick_rotation = 0
        self.minor_ticks = True
        self._rot_need = 0.0

    # ------------------------------------------------------------------ configuration
    def apply_config(self, cfg: AxisConfig):
        self.decimals = cfg.decimals
        self.tick_format = cfg.tick_format
        self.date_format = cfg.date_format or "%Y-%m-%d"
        self.minor_ticks = cfg.minor_ticks
        if getattr(self, "is_date", False) or self.tick_format == "date":
            self.enableAutoSIPrefix(False)
        else:
            self.enableAutoSIPrefix(True)
        if self.orientation in ("bottom", "top") and cfg.tick_rotation != self.tick_rotation:
            self._rot_need = 0.0
        self.tick_rotation = int(cfg.tick_rotation) if self.orientation in ("bottom", "top") else 0
        if cfg.major_step and cfg.major_step > 0:
            levels = [(cfg.major_step, 0.0)]
            if cfg.minor_ticks:
                levels.append((cfg.major_step / 5.0, 0.0))
            self.setTickSpacing(levels=levels)
        else:
            self.setTickSpacing()
        self.picture = None
        self.update()

    # ------------------------------------------------------------------ ticks
    def tickValues(self, minVal, maxVal, size):
        levels = super().tickValues(minVal, maxVal, size)
        if not self.minor_ticks and levels:
            levels = levels[:1]
        return levels

    def tickStrings(self, values, scale, spacing):
        if getattr(self, "is_categorical", False):
            return [str(v) for v in values]
        fmt = self.tick_format
        if getattr(self, "is_date", False) or fmt == "date":
            strings = []
            for v in values:
                try:
                    strings.append(datetime.datetime.fromtimestamp(v).strftime(self.date_format))
                except Exception:
                    strings.append("")
            return strings
        if self.logMode and fmt in ("fixed", "auto"):
            return super().tickStrings(values, scale, spacing)
        if fmt == "auto":
            return super().tickStrings(values, scale, spacing)
        vals = [10 ** v for v in values] if self.logMode else values
        d = self.decimals
        try:
            if fmt == "sci":
                return [f"{v:.{d}e}" for v in vals]
            if fmt == "percent":
                return [f"{v * 100:.{d}f}%" for v in vals]
            if fmt == "thousands":
                return [f"{v:,.{d}f}" for v in vals]
            return [f"{v:.{d}f}" for v in vals]
        except Exception:
            return super().tickStrings(values, scale, spacing)

    # ------------------------------------------------------------------ rotated tick labels
    def _rotated(self):
        return bool(self.tick_rotation) and self.orientation in ("bottom", "top")

    def _updateMaxTextSize(self, x):
        if self._rotated() and self._rot_need:
            x = max(x, self._rot_need)
        super()._updateMaxTextSize(x)

    def generateDrawSpecs(self, p):
        specs = super().generateDrawSpecs(p)
        if self._rotated() and specs is not None:
            text_specs = specs[2]
            if text_specs:
                a = math.radians(abs(self.tick_rotation))
                need = max(r.width() * math.sin(a) + r.height() * math.cos(a) for r, _, _ in text_specs)
                if abs(need - self._rot_need) > 1:
                    self._rot_need = need
                    self._updateMaxTextSize(need)
        return specs

    def drawPicture(self, p, axisSpec, tickSpecs, textSpecs):
        if not self._rotated():
            return super().drawPicture(p, axisSpec, tickSpecs, textSpecs)

        p.setRenderHint(p.RenderHint.Antialiasing, False)
        p.setRenderHint(p.RenderHint.TextAntialiasing, True)
        pen, p1, p2 = axisSpec
        p.setPen(pen)
        p.drawLine(p1, p2)
        for pen, p1, p2 in tickSpecs:
            p.setPen(pen)
            p.drawLine(p1, p2)

        if self.style["tickFont"] is not None:
            p.setFont(self.style["tickFont"])
        p.setPen(self.textPen())
        p.setClipRect(self.boundingRect().toAlignedRect())
        angle = self.tick_rotation
        for rect, _flags, text in textSpecs:
            p.save()
            p.translate(rect.center().x(), rect.top())
            p.rotate(-angle)
            w, h = rect.width() + 2, rect.height()
            if angle > 0:   # text ends at the tick and runs down-left (Excel style)
                r = QRectF(-w, -h / 2, w, h)
                fl = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            else:           # text starts at the tick and runs down-right
                r = QRectF(0, -h / 2, w, h)
                fl = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            p.drawText(r, int(fl | Qt.TextFlag.TextDontClip), text)
            p.restore()
