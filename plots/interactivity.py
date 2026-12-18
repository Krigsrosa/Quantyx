"""Plot interactivity: crosshair, hover readout, double-click-to-format and context menu shortcuts."""
from __future__ import annotations

import datetime

import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QAction
from utils.i18n import tr, LanguageManager

from plots.plot_utils import fg_color


class PlotInteractivity(QObject):
    """Attaches crosshair, coordinate/point hover readout and double-click-to-format to a PlotWidget."""

    element_activated = pyqtSignal(str)   # "text" | "x_axis" | "y_axis" | "y2_axis" | "legend" | "options"
    point_clicked = pyqtSignal(int)       # dataframe positional index when available

    def __init__(self, plot_widget: pg.PlotWidget, parent=None):
        super().__init__(parent or plot_widget)
        self.pw = plot_widget
        self.crosshair_enabled = False
        self._vline = None
        self._hline = None
        self._readout = None
        self._hover_points = None         # optional tuple (x_arr, y_arr, labels_or_none, row_indices_or_none)

        self._proxy = pg.SignalProxy(self.pw.scene().sigMouseMoved, rateLimit=40, slot=self._on_mouse_moved)
        self.pw.scene().sigMouseClicked.connect(self._on_mouse_clicked)
        self._install_context_menu()

    # ------------------------------------------------------------------ hover data registration
    def set_hover_data(self, x_vals=None, y_vals=None, labels=None, row_indices=None):
        if x_vals is None or y_vals is None or len(x_vals) == 0:
            self._hover_points = None
            return
        x_arr = np.asarray(x_vals, dtype=float)
        y_arr = np.asarray(y_vals, dtype=float)
        # Keep hover lookup fast even on 100k+ point datasets
        if len(x_arr) > 25000:
            step = max(1, len(x_arr) // 25000)
            x_arr = x_arr[::step]
            y_arr = y_arr[::step]
            labels = labels[::step] if labels is not None else None
            row_indices = row_indices[::step] if row_indices is not None else None
        self._hover_points = (x_arr, y_arr, labels, row_indices)

    def reset_overlays(self):
        """Must be called after ``plot_widget.clear()`` because clear removes scene items."""
        self._vline = None
        self._hline = None
        self._readout = None
        if self.crosshair_enabled:
            self._ensure_crosshair()

    # ------------------------------------------------------------------ crosshair
    def set_crosshair(self, enabled: bool):
        self.crosshair_enabled = bool(enabled)
        if self.crosshair_enabled:
            self._ensure_crosshair()
        else:
            self._remove_crosshair()

    def _ensure_crosshair(self):
        if self._vline is not None:
            return
        pen = pg.mkPen(fg_color(), width=1, style=Qt.PenStyle.DotLine)
        self._vline = pg.InfiniteLine(angle=90, movable=False, pen=pen)
        self._hline = pg.InfiniteLine(angle=0, movable=False, pen=pen)
        self._vline.setZValue(90)
        self._hline.setZValue(90)
        self._vline.hide()
        self._hline.hide()
        self.pw.addItem(self._vline, ignoreBounds=True)
        self.pw.addItem(self._hline, ignoreBounds=True)

        bg = pg.mkColor(pg.getConfigOption("background")); bg.setAlpha(215)
        self._readout = pg.TextItem("", color=fg_color(), border=pg.mkPen(fg_color(), width=1),
                                    fill=pg.mkBrush(bg), anchor=(0.0, 1.0))
        self._readout.setZValue(95)
        self._readout.hide()
        self.pw.addItem(self._readout, ignoreBounds=True)

    def _remove_crosshair(self):
        for attr in ("_vline", "_hline", "_readout"):
            item = getattr(self, attr)
            if item is not None:
                try:
                    self.pw.removeItem(item)
                except Exception:
                    pass
                setattr(self, attr, None)

    def _format_x(self, val: float) -> str:
        ax = self.pw.getAxis("bottom")
        if getattr(ax, "is_date", False):
            try:
                return datetime.datetime.fromtimestamp(val).strftime(getattr(ax, "date_format", "%Y-%m-%d"))
            except Exception:
                pass
        dec = getattr(ax, "decimals", 2)
        return f"{val:.{dec}f}"

    def _format_y(self, val: float) -> str:
        ay = self.pw.getAxis("left")
        dec = getattr(ay, "decimals", 2)
        return f"{val:.{dec}f}"

    def _nearest_point(self, vx: float, vy: float):
        if self._hover_points is None:
            return None
        x_arr, y_arr, labels, row_indices = self._hover_points
        vb = self.pw.getPlotItem().vb
        xr, yr = vb.viewRange()
        dx = (xr[1] - xr[0]) or 1.0
        dy = (yr[1] - yr[0]) or 1.0
        dist2 = ((x_arr - vx) / dx) ** 2 + ((y_arr - vy) / dy) ** 2
        idx = int(np.argmin(dist2))
        if dist2[idx] <= 0.025 ** 2:      # within ~2.5% of view diagonal
            lbl = labels[idx] if labels is not None else None
            ridx = int(row_indices[idx]) if row_indices is not None else None
            return float(x_arr[idx]), float(y_arr[idx]), lbl, ridx
        return None

    def _on_mouse_moved(self, evt):
        if not self.crosshair_enabled:
            return
        pos = evt[0]
        pi = self.pw.getPlotItem()
        if not pi.sceneBoundingRect().contains(pos):
            if self._vline:
                self._vline.hide(); self._hline.hide(); self._readout.hide()
            return
        self._ensure_crosshair()
        pt = pi.vb.mapSceneToView(pos)
        vx, vy = float(pt.x()), float(pt.y())
        self._vline.setPos(vx)
        self._hline.setPos(vy)
        self._vline.show(); self._hline.show()

        nearest = self._nearest_point(vx, vy)
        if nearest is not None:
            nx, ny, lbl, _ = nearest
            text = f"{lbl}\nX: {self._format_x(nx)}\nY: {self._format_y(ny)}" if lbl else f"X: {self._format_x(nx)}\nY: {self._format_y(ny)}"
            self._readout.setPos(nx, ny)
        else:
            text = f"X: {self._format_x(vx)}, Y: {self._format_y(vy)}"
            self._readout.setPos(vx, vy)
        self._readout.setText(text)
        self._readout.show()

    # ------------------------------------------------------------------ double-click & point pick
    def hit_test_section(self, scene_pos) -> str:
        """Maps a scene coordinate to the PropertiesPanel section name (Excel/Tableau style)."""
        pi = self.pw.getPlotItem()
        vb_rect = pi.vb.sceneBoundingRect()
        legend = getattr(pi, "legend", None)
        if legend is not None and legend.isVisible() and legend.sceneBoundingRect().contains(scene_pos):
            return "legend"
        if pi.titleLabel.isVisible() and pi.titleLabel.sceneBoundingRect().contains(scene_pos):
            return "text"
        # Compare against the ViewBox rect because AxisItem.sceneBoundingRect includes grid lines
        if scene_pos.y() > vb_rect.bottom():
            return "x_axis"
        if scene_pos.x() < vb_rect.left():
            return "y_axis"
        right = pi.getAxis("right")
        if scene_pos.x() > vb_rect.right() and right.isVisible() and right.style.get("showValues"):
            return "y2_axis"
        return "options"

    def _on_mouse_clicked(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.scenePos()
        if event.double():
            section = self.hit_test_section(pos)
            self.element_activated.emit(section)
            return
        # Single click near a data point emits its row index (for table highlight)
        if self._hover_points is not None:
            pi = self.pw.getPlotItem()
            if pi.vb.sceneBoundingRect().contains(pos):
                pt = pi.vb.mapSceneToView(pos)
                nearest = self._nearest_point(float(pt.x()), float(pt.y()))
                if nearest is not None and nearest[3] is not None:
                    self.point_clicked.emit(nearest[3])

    # ------------------------------------------------------------------ context menu
    def _install_context_menu(self):
        menu = self.pw.getPlotItem().vb.menu
        if menu is None:
            return
        menu.addSeparator()
        self._act_reset = QAction(tr("ctx.reset_view"), menu)
        self._act_reset.triggered.connect(self.pw.autoRange)
        menu.addAction(self._act_reset)

        self._act_cross = QAction(tr("ctx.toggle_crosshair"), menu)
        self._act_cross.triggered.connect(lambda: self.set_crosshair(not self.crosshair_enabled))
        menu.addAction(self._act_cross)

        self._ctx_format_actions = []
        for key, sec in (("ctx.fmt_title", "text"),
                         ("ctx.fmt_x", "x_axis"),
                         ("ctx.fmt_y", "y_axis"),
                         ("ctx.fmt_opts", "options")):
            act = QAction(tr(key), menu)
            act.triggered.connect(lambda _checked=False, s=sec: self.element_activated.emit(s))
            menu.addAction(act)
            self._ctx_format_actions.append((act, key))
        LanguageManager.signals().language_changed.connect(self._retranslate_context_menu)

    def _retranslate_context_menu(self, _lang: str = ""):
        try:
            self._act_reset.setText(tr("ctx.reset_view"))
            self._act_cross.setText(tr("ctx.toggle_crosshair"))
            for act, key in self._ctx_format_actions:
                act.setText(tr(key))
        except RuntimeError:
            pass
