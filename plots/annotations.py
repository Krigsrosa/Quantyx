"""Draws user-defined reference lines, shaded bands and text annotations on any PlotWidget."""
from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import Qt

from plots.style.config import Annotation
from plots.style.series import LINE_STYLES


class AnnotationLayer:
    """Manages pyqtgraph items created from ``PlotConfig.annotations`` so they can be replaced on restyle."""

    def __init__(self):
        self._items: list = []

    def clear(self, plot_widget: pg.PlotWidget):
        for item in self._items:
            try:
                plot_widget.removeItem(item)
            except Exception:
                pass
        self._items = []

    def apply(self, plot_widget: pg.PlotWidget, annotations: list[Annotation], log_x: bool = False, log_y: bool = False):
        self.clear(plot_widget)
        if not annotations:
            return

        for ann in annotations:
            kind = ann.kind
            pen_style = LINE_STYLES.get(ann.line_style, Qt.PenStyle.DashLine)
            pen = pg.mkPen(ann.color or "#d62728", width=ann.line_width or 1.5, style=pen_style)

            if kind in ("hline", "vline"):
                is_h = kind == "hline"
                val = float(ann.value)
                use_log = log_y if is_h else log_x
                if use_log:
                    if val <= 0:
                        continue
                    val = float(np.log10(val))
                label_opts = None
                if ann.label:
                    label_opts = {"position": 0.92 if is_h else 0.9, "color": ann.color or "#d62728"}
                line = pg.InfiniteLine(
                    pos=val, angle=0 if is_h else 90, pen=pen,
                    label=ann.label if ann.label else None,
                    labelOpts=label_opts,
                )
                line.setZValue(50)
                plot_widget.addItem(line)
                self._items.append(line)

            elif kind in ("hband", "vband"):
                if ann.value2 is None:
                    continue
                is_h = kind == "hband"
                lo, hi = sorted((float(ann.value), float(ann.value2)))
                use_log = log_y if is_h else log_x
                if use_log:
                    if lo <= 0 or hi <= 0:
                        continue
                    lo, hi = float(np.log10(lo)), float(np.log10(hi))
                fill = pg.mkColor(ann.color or "#2ecc71")
                fill.setAlpha(int(round(max(0.0, min(1.0, float(ann.alpha))) * 255)))
                edge = pg.mkColor(ann.color or "#2ecc71")
                edge.setAlpha(140)
                reg = pg.LinearRegionItem(
                    values=(lo, hi),
                    orientation="horizontal" if is_h else "vertical",
                    brush=pg.mkBrush(fill),
                    pen=pg.mkPen(edge, width=1, style=pen_style),
                    movable=False,
                )
                reg.setZValue(-10)
                plot_widget.addItem(reg)
                self._items.append(reg)
                if ann.label:
                    # Place label near top/right of the band using an InfLineLabel on the upper edge
                    lbl = pg.InfLineLabel(reg.lines[1], text=ann.label, position=0.92,
                                          color=ann.color or "#2ecc71")
                    self._items.append(lbl)

            elif kind == "text":
                if not ann.label or ann.value2 is None:
                    continue
                x_v, y_v = float(ann.value), float(ann.value2)
                if log_x:
                    if x_v <= 0:
                        continue
                    x_v = float(np.log10(x_v))
                if log_y:
                    if y_v <= 0:
                        continue
                    y_v = float(np.log10(y_v))
                bg = pg.mkColor(pg.getConfigOption("background"))
                bg.setAlpha(210)
                txt = pg.TextItem(
                    ann.label,
                    color=ann.color or pg.getConfigOption("foreground"),
                    border=pg.mkPen(ann.color or "#888888", width=1),
                    fill=pg.mkBrush(bg),
                    anchor=(0.0, 1.0),
                )
                txt.setPos(x_v, y_v)
                txt.setZValue(60)
                plot_widget.addItem(txt)
                self._items.append(txt)
