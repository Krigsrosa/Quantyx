"""Minitab-style quality charts: I-MR Control Chart and Normal Probability Plot."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pyqtgraph as pg
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QVBoxLayout, QSplitter
from scipy import stats

from plots.base_plot import BasePlotWidget
from plots.plot_utils import FormattedAxisItem, configure_plot, fg_color, add_limit_lines
from plots.stats_overlays import imr_stats, normal_probability_stats
from utils.i18n import tr

_PROB_TICKS_PCT = (0.1, 1, 5, 10, 20, 30, 50, 70, 80, 90, 95, 99, 99.9)


class ControlChartWidget(BasePlotWidget):
    """Individuals (I) and Moving Range (MR) control chart with synchronized X axes."""
    kind = "imr"

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.splitter = QSplitter(Qt.Orientation.Vertical)

        # Top: Individuals (I) chart — exposed as self.plot_widget for BasePlotWidget
        self.axis_x = FormattedAxisItem(orientation="bottom", decimals=0)
        self.axis_y = FormattedAxisItem(orientation="left", decimals=2)
        self.plot_widget = pg.PlotWidget(axisItems={"bottom": self.axis_x, "left": self.axis_y})
        configure_plot(self.plot_widget)

        # Bottom: Moving Range (MR) chart
        self.mr_axis_x = FormattedAxisItem(orientation="bottom", decimals=0)
        self.mr_axis_y = FormattedAxisItem(orientation="left", decimals=2)
        self.mr_plot_widget = pg.PlotWidget(axisItems={"bottom": self.mr_axis_x, "left": self.mr_axis_y})
        configure_plot(self.mr_plot_widget)
        self.mr_plot_widget.setXLink(self.plot_widget)

        self.splitter.addWidget(self.plot_widget)
        self.splitter.addWidget(self.mr_plot_widget)
        self.splitter.setSizes([380, 260])
        layout.addWidget(self.splitter)

    def plot_data(self, df, y_col, props=None):
        props = self._begin(props)
        self.mr_plot_widget.clear()
        try:
            self._render(df, y_col, props)
        finally:
            self._finish()

    def _finish(self):
        super()._finish()
        # Sync background & grid on the MR subplot
        bg = self.config.figure.background or pg.getConfigOption("background")
        fg = fg_color()
        self.mr_plot_widget.setBackground(bg)
        for name in ("left", "bottom", "top", "right"):
            ax = self.mr_plot_widget.getAxis(name)
            ax.setPen(pg.mkPen(fg))
            ax.setTextPen(pg.mkPen(fg))
        self.mr_plot_widget.showGrid(x=self.config.x_axis.grid, y=self.config.y_axis.grid,
                                     alpha=self.config.y_axis.grid_alpha)

    def _add_control_line(self, pw, val, label, color, style=Qt.PenStyle.DashLine):
        line = pg.InfiniteLine(pos=val, angle=0, pen=pg.mkPen(color, width=1.6, style=style),
                               label=f"{label}={val:.3g}", labelOpts={"position": 0.94, "color": color})
        pw.addItem(line)

    def _render(self, df, y_col, props):
        if not y_col or y_col == "None" or y_col not in df.columns:
            return
        if not pd.api.types.is_numeric_dtype(df[y_col]):
            return
        res = imr_stats(df[y_col].to_numpy(dtype=float))
        if res is None:
            return

        vals = res["values"]
        mr = res["mr"]
        idx_i = np.arange(1, len(vals) + 1, dtype=float)
        idx_mr = np.arange(2, len(vals) + 1, dtype=float)
        base_col = pg.mkColor(props.get("color_base", "#1f77b4"))

        # --- I Chart
        self.auto.update(title=tr("plot.imr_title", col=y_col), x=tr("plot.imr_obs"), y=tr("plot.imr_ind"))
        self.plot_widget.plot(idx_i, vals, pen=pg.mkPen(base_col, width=1.8),
                              symbol="o", symbolSize=5, symbolBrush=pg.mkBrush(base_col), symbolPen=pg.mkPen(base_col))
        if len(res["i_ooc"]) > 0:
            ooc = res["i_ooc"]
            self.plot_widget.addItem(pg.ScatterPlotItem(
                x=idx_i[ooc], y=vals[ooc], size=9, symbol="s",
                pen=pg.mkPen("#d62728", width=1.5), brush=pg.mkBrush("#d62728")))

        self._add_control_line(self.plot_widget, res["i_ucl"], "UCL", "#d62728")
        self._add_control_line(self.plot_widget, res["x_bar"], "X̄", "#2ca02c", Qt.PenStyle.SolidLine)
        self._add_control_line(self.plot_widget, res["i_lcl"], "LCL", "#d62728")
        add_limit_lines(self.plot_widget, props, "horizontal")

        # --- MR Chart
        self.mr_plot_widget.setTitle(tr("plot.imr_mr_title"), color=fg_color().name())
        self.mr_plot_widget.setLabel("bottom", tr("plot.imr_obs"))
        self.mr_plot_widget.setLabel("left", tr("plot.imr_mr"))
        self.mr_plot_widget.plot(idx_mr, mr, pen=pg.mkPen(base_col, width=1.8),
                                 symbol="o", symbolSize=5, symbolBrush=pg.mkBrush(base_col), symbolPen=pg.mkPen(base_col))
        if len(res["mr_ooc"]) > 0:
            ooc_m = res["mr_ooc"]
            self.mr_plot_widget.addItem(pg.ScatterPlotItem(
                x=idx_mr[ooc_m], y=mr[ooc_m], size=9, symbol="s",
                pen=pg.mkPen("#d62728", width=1.5), brush=pg.mkBrush("#d62728")))

        self._add_control_line(self.mr_plot_widget, res["mr_ucl"], "UCL", "#d62728")
        self._add_control_line(self.mr_plot_widget, res["mr_bar"], "MR̄", "#2ca02c", Qt.PenStyle.SolidLine)
        self._add_control_line(self.mr_plot_widget, res["mr_lcl"], "LCL", "#d62728")


class ProbabilityPlotWidget(BasePlotWidget):
    """Minitab-style Normal Probability Plot with 95% confidence bands and Anderson-Darling test."""
    kind = "probplot"

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.axis_x = FormattedAxisItem(orientation="bottom", decimals=2)
        self.axis_y = FormattedAxisItem(orientation="left", decimals=1)
        self.plot_widget = pg.PlotWidget(axisItems={"bottom": self.axis_x, "left": self.axis_y})
        configure_plot(self.plot_widget)
        layout.addWidget(self.plot_widget)

    def plot_data(self, df, y_col, props=None):
        props = self._begin(props)
        try:
            self._render(df, y_col, props)
        finally:
            self._finish()

    def _render(self, df, y_col, props):
        if not y_col or y_col == "None" or y_col not in df.columns:
            return
        if not pd.api.types.is_numeric_dtype(df[y_col]):
            return
        res = normal_probability_stats(df[y_col].to_numpy(dtype=float))
        if res is None:
            return

        self.auto.update(title=tr("plot.prob_title", col=y_col), x=y_col, y=tr("plot.prob_y"))
        base_col = pg.mkColor(props.get("color_base", "#1f77b4"))
        fg = fg_color()

        # Observed points
        self.plot_widget.plot(res["x_obs"], res["z_obs"], pen=None, symbol="o", symbolSize=6,
                              symbolBrush=pg.mkBrush(base_col), symbolPen=pg.mkPen(base_col))
        # Reference normal line and 95% confidence curves
        self.plot_widget.addItem(pg.PlotCurveItem(x=res["x_line"], y=res["z_line"],
                                                  pen=pg.mkPen("#d62728", width=2.0)))
        ci_pen = pg.mkPen("#d62728", width=1.2, style=Qt.PenStyle.DashLine)
        self.plot_widget.addItem(pg.PlotCurveItem(x=res["x_lo"], y=res["z_line"], pen=ci_pen))
        self.plot_widget.addItem(pg.PlotCurveItem(x=res["x_hi"], y=res["z_line"], pen=ci_pen))

        # Normal probability scale ticks on the left axis
        prob_ticks = [(float(stats.norm.ppf(p / 100.0)), f"{p:g}") for p in _PROB_TICKS_PCT]
        self.axis_y.is_categorical = True
        self.plot_widget.getAxis("left").setTicks([prob_ticks])

        # Minitab summary box (Mean, StDev, N, AD, P-Value)
        p_str = "< 0.005" if res["p_value"] < 0.005 else f"{res['p_value']:.3f}"
        summary = (f"Mean: {res['mean']:.4g}\n"
                   f"StDev: {res['std']:.4g}\n"
                   f"N: {res['n']}\n"
                   f"AD: {res['ad']:.3f}\n"
                   f"P-Value: {p_str}")
        bg = pg.mkColor(pg.getConfigOption("background")); bg.setAlpha(215)
        box = pg.TextItem(summary, color=fg, border=pg.mkPen(fg, width=1),
                          fill=pg.mkBrush(bg), anchor=(0.0, 0.0))
        box.setPos(float(res["x_obs"][0]), float(res["z_line"][-1]))
        box.setZValue(60)
        self.plot_widget.addItem(box)
        add_limit_lines(self.plot_widget, props, "vertical")
