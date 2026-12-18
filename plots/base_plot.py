"""Base class of the standard plot widgets: separates data rendering from styling.

Subclasses implement ``_render(...)`` (data -> pyqtgraph items) and call ``_begin`` / ``_finish`` from
their public ``plot_data``. ``restyle`` re-applies only the style, without touching the data.
"""
from __future__ import annotations

import pyqtgraph as pg
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget

from plots.annotations import AnnotationLayer
from plots.interactivity import PlotInteractivity
from plots.style.applier import StyleApplier
from plots.style.config import PlotConfig, default_config


class BasePlotWidget(QWidget):
    kind = "generic"
    log_axes: tuple = ()          # axes ("x", "y") that support log scale for this plot type
    element_activated = pyqtSignal(str)
    point_clicked = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config: PlotConfig = default_config(self.kind)
        self.auto = {"title": "", "x": "", "y": "", "title_suffix": ""}
        self.has_rendered = False
        self._applier = StyleApplier()
        self._annotations = AnnotationLayer()
        self._style_state: dict = {}
        self._colorbar = None
        self._vb2 = None
        self._y2_bounds = None
        self._interactivity: PlotInteractivity | None = None
        self._crosshair_enabled = False

    def ensure_interactivity(self) -> PlotInteractivity:
        if self._interactivity is None:
            self._interactivity = PlotInteractivity(self.plot_widget, parent=self)
            self._interactivity.element_activated.connect(self.element_activated)
            self._interactivity.point_clicked.connect(self.point_clicked)
            if self._crosshair_enabled:
                self._interactivity.set_crosshair(True)
        return self._interactivity

    def set_crosshair(self, enabled: bool):
        self._crosshair_enabled = bool(enabled)
        if hasattr(self, "plot_widget"):
            self.ensure_interactivity().set_crosshair(self._crosshair_enabled)

    def reset_view(self):
        if hasattr(self, "plot_widget"):
            self.plot_widget.autoRange()

    # ------------------------------------------------------------------ template steps
    def _begin(self, props):
        """Resolves the config, clears the plot and sets the axis scale (before items are added)."""
        props = props if props is not None else {}
        self.config = PlotConfig.from_legacy(props, self.kind)
        self.auto = {"title": "", "x": "", "y": "", "title_suffix": ""}
        self.plot_widget.clear()
        self._annotations._items = []
        self.ensure_interactivity().reset_overlays()
        self._interactivity.set_hover_data(None)
        self.clear_colorbar()
        self.clear_secondary()
        StyleApplier.set_scale(self.plot_widget.getPlotItem(), self.config, self.log_axes)
        return props

    def _finish(self):
        self._finish_secondary()
        self._style_state['vb2'] = self._vb2
        self._applier.apply(self.plot_widget, self.config, self.auto, self._style_state)
        self._annotations.apply(self.plot_widget, self.config.annotations,
                                log_x=self.is_log("x"), log_y=self.is_log("y"))
        self.has_rendered = True

    # ------------------------------------------------------------------ secondary Y axis
    def ensure_secondary(self):
        """Creates (once per render) the ViewBox linked to the right axis."""
        if self._vb2 is not None:
            return self._vb2
        pi = self.plot_widget.getPlotItem()
        pi.showAxis("right")
        vb2 = pg.ViewBox()
        pi.scene().addItem(vb2)
        axis = pi.getAxis("right")
        axis.linkToView(vb2)
        axis.setStyle(showValues=True)
        vb2.setXLink(pi)
        vb2.setGeometry(pi.vb.sceneBoundingRect())
        pi.vb.sigResized.connect(self._sync_secondary)
        self._vb2 = vb2
        self._y2_bounds = None
        return vb2

    def _sync_secondary(self):
        if self._vb2 is not None:
            pi = self.plot_widget.getPlotItem()
            self._vb2.setGeometry(pi.vb.sceneBoundingRect())
            self._vb2.linkedViewChanged(pi.vb, self._vb2.XAxis)

    def add_y2_plot(self, x, y, name=None, **kwargs):
        """Adds a PlotDataItem to the secondary axis (and to the legend)."""
        import numpy as np
        vb2 = self.ensure_secondary()
        item = pg.PlotDataItem(x, y, name=name, **kwargs)
        vb2.addItem(item)
        y_arr = np.asarray(y, dtype=float)
        y_arr = y_arr[np.isfinite(y_arr)]
        if len(y_arr):
            lo, hi = float(y_arr.min()), float(y_arr.max())
            self._y2_bounds = (lo, hi) if self._y2_bounds is None else (min(lo, self._y2_bounds[0]), max(hi, self._y2_bounds[1]))
        if name:
            pi = self.plot_widget.getPlotItem()
            if pi.legend is None:
                pi.addLegend()
            pi.legend.addItem(item, name)
        return item

    def _finish_secondary(self):
        if self._vb2 is None:
            return
        lo, hi = self._y2_bounds if self._y2_bounds else (0.0, 1.0)
        pad = ((hi - lo) or 1.0) * 0.05
        self._vb2.setYRange(lo - pad, hi + pad, padding=0)
        self._sync_secondary()

    def clear_secondary(self):
        vb2 = self._vb2
        if vb2 is None:
            return
        pi = self.plot_widget.getPlotItem()
        try:
            pi.vb.sigResized.disconnect(self._sync_secondary)
        except (TypeError, RuntimeError):
            pass
        axis = pi.getAxis("right")
        axis.linkToView(pi.vb)
        axis.setStyle(showValues=False)
        axis.setLabel("")
        axis.showLabel(False)
        axis.setGrid(False)
        vb2.setXLink(None)
        vb2.clear()
        if vb2.scene() is not None:
            vb2.scene().removeItem(vb2)
        self._vb2 = None
        self._y2_bounds = None
        self._style_state.pop('vb2', None)

    # ------------------------------------------------------------------ colorbar
    def set_colorbar(self, colormap: str, vmin: float, vmax: float, label: str = ""):
        """Adds a colorbar at the right of the plot (replaces any previous one)."""
        self.clear_colorbar()
        try:
            cmap = pg.colormap.get(colormap, source="matplotlib")
        except Exception:
            cmap = pg.colormap.get("viridis", source="matplotlib")
        bar = pg.ColorBarItem(values=(vmin, vmax), colorMap=cmap, label=label or None,
                              interactive=False, width=18, colorMapMenu=False)
        from plots.style.applier import _contrast_fg
        fg = _contrast_fg(self.config.figure.background) if self.config.figure.background else pg.mkColor(pg.getConfigOption("foreground"))
        for ax_name in ("left", "right", "top", "bottom"):
            ax = bar.getAxis(ax_name)
            ax.setPen(pg.mkPen(fg))
            ax.setTextPen(pg.mkPen(fg))
        pi = self.plot_widget.getPlotItem()
        pi.layout.addItem(bar, 2, 5)
        pi.layout.setColumnFixedWidth(4, 5)
        self._colorbar = bar
        return bar

    def clear_colorbar(self):
        bar = self._colorbar
        if bar is None:
            return
        pi = self.plot_widget.getPlotItem()
        try:
            pi.layout.removeItem(bar)
        except Exception:
            pass
        if bar.scene() is not None:
            bar.scene().removeItem(bar)
        bar.setParentItem(None)
        pi.layout.setColumnFixedWidth(4, 0)
        self._colorbar = None

    # ------------------------------------------------------------------ helpers for subclasses
    def is_log(self, axis: str) -> bool:
        ctrl = self.plot_widget.getPlotItem().ctrl
        return (ctrl.logXCheck if axis == "x" else ctrl.logYCheck).isChecked()

    # ------------------------------------------------------------------ fast path
    def scale_matches(self, config: PlotConfig) -> bool:
        """True if the log/linear state of the axes already matches ``config``."""
        return (self.is_log("x") == (config.x_axis.scale == "log" and "x" in self.log_axes)
                and self.is_log("y") == (config.y_axis.scale == "log" and "y" in self.log_axes))

    def restyle(self, props=None) -> bool:
        """Re-applies only the style. Returns False when a full re-render is required."""
        if not self.has_rendered:
            return False
        config = PlotConfig.from_legacy(props, self.kind) if props is not None else self.config
        if not self.scale_matches(config):
            return False
        self.config = config
        self._finish()
        return True
