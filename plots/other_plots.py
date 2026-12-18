"""Additional professional chart types: Pie / Donut Chart and Radar / Spider Chart."""
from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
import pyqtgraph as pg
from PyQt6.QtCore import Qt, QRectF, QPointF
from PyQt6.QtGui import QPainterPath, QColor, QPen, QBrush, QFont
from PyQt6.QtWidgets import QVBoxLayout, QGraphicsPathItem

from plots.base_plot import BasePlotWidget
from plots.plot_utils import configure_plot, fg_color, get_cat_color
from plots.style.series import get_series, series_label, ordered
from utils.i18n import tr


# ------------------------------------------------------------------ Shared Data Preparation Helpers
def prepare_pie_data(df: pd.DataFrame, cat_col: str, val_col: str | None, opts: dict) -> tuple[list[str], np.ndarray, float]:
    """Aggregates, sorts, and optionally groups Top-N slices for Pie / Donut charts."""
    if df is None or df.empty or not cat_col or cat_col == "None" or cat_col not in df.columns:
        return [], np.array([], dtype=float), 0.0

    agg = opts.get("agg", "sum")
    use_val = bool(val_col and val_col != "None" and val_col in df.columns and pd.api.types.is_numeric_dtype(df[val_col]))

    if not use_val or agg == "count":
        s = df[cat_col].dropna().astype(str).value_counts().astype(float)
    else:
        sub = df[[cat_col, val_col]].dropna()
        if sub.empty:
            return [], np.array([], dtype=float), 0.0
        grp = sub.groupby(sub[cat_col].astype(str))[val_col]
        if agg == "mean":
            s = grp.mean().astype(float)
        elif agg == "median":
            s = grp.median().astype(float)
        else:
            s = grp.sum().astype(float)

    # Keep only positive values for pie wedges
    s = s[s > 0]
    if s.empty:
        return [], np.array([], dtype=float), 0.0

    sort_by = opts.get("sort_by", "value_desc")
    if sort_by == "value_asc":
        s = s.sort_values(ascending=True)
    elif sort_by == "name":
        s = s.sort_index()
    else:
        s = s.sort_values(ascending=False)

    top_n = int(opts.get("top_n", 8) or 0)
    if top_n > 0 and len(s) > top_n:
        head = s.iloc[:top_n]
        other_sum = float(s.iloc[top_n:].sum())
        other_lbl = tr("plot.pie_other")
        s = pd.concat([head, pd.Series([other_sum], index=[other_lbl])])

    labels = [str(k) for k in s.index]
    values = s.to_numpy(dtype=float)
    total = float(values.sum())
    return labels, values, total


def prepare_radar_data(
    df: pd.DataFrame,
    num_cols: list[str],
    color_col: str | None,
    opts: dict,
) -> tuple[list[str], list[tuple[str, np.ndarray, np.ndarray]]]:
    """Prepares radar axes and normalized [0..1] + raw arrays per series."""
    if df is None or df.empty:
        return [], []

    cols = [c for c in (num_cols or []) if c in df.columns and pd.api.types.is_numeric_dtype(df[c])]
    if len(cols) < 3:
        # Fallback: first 6 numeric columns (excluding 'index')
        all_num = [c for c in df.select_dtypes(include=[np.number]).columns if str(c).lower() != "index"]
        cols = all_num[:6]
    if len(cols) < 3:
        return [], []

    agg = opts.get("agg", "mean")
    norm = opts.get("norm", "minmax")

    def _agg_df(sub: pd.DataFrame) -> np.ndarray:
        if agg == "median":
            return sub[cols].median().to_numpy(dtype=float)
        if agg == "min":
            return sub[cols].min().to_numpy(dtype=float)
        if agg == "max":
            return sub[cols].max().to_numpy(dtype=float)
        if agg == "sum":
            return sub[cols].sum().to_numpy(dtype=float)
        return sub[cols].mean().to_numpy(dtype=float)

    raw_series: list[tuple[str, np.ndarray]] = []
    use_group = bool(color_col and color_col != "None" and color_col in df.columns)
    if use_group:
        for grp_name, sub in df.groupby(df[color_col].astype(str), sort=True):
            vals = _agg_df(sub)
            if np.all(np.isfinite(vals)):
                raw_series.append((str(grp_name), vals))
        # Cap to 12 groups so radar stays readable
        raw_series = raw_series[:12]
    else:
        vals = _agg_df(df)
        if np.all(np.isfinite(vals)):
            raw_series.append((tr("plot.radar_all"), vals))

    if not raw_series:
        return cols, []

    # Normalization across axes
    mat = np.vstack([v for _, v in raw_series])  # shape: (n_series, n_axes)
    if norm == "minmax":
        # Use dataset column min/max so single-series radars also normalize meaningfully
        col_min = df[cols].min().to_numpy(dtype=float)
        col_max = df[cols].max().to_numpy(dtype=float)
        span = np.where((col_max - col_min) > 0, col_max - col_min, 1.0)
        norm_mat = np.clip((mat - col_min) / span, 0.0, 1.0)
    elif norm == "max":
        col_max = np.maximum(np.nanmax(np.abs(df[cols].to_numpy(dtype=float)), axis=0), 1e-12)
        norm_mat = np.clip(mat / col_max, 0.0, 1.0)
    else:
        gmax = float(np.nanmax(np.abs(mat))) if np.isfinite(mat).any() else 1.0
        gmax = gmax if gmax > 0 else 1.0
        norm_mat = np.clip(mat / gmax, 0.0, 1.0)

    out = [(raw_series[i][0], norm_mat[i], raw_series[i][1]) for i in range(len(raw_series))]
    return cols, out


# ------------------------------------------------------------------ Pie / Donut Plot Widget
class PiePlotWidget(BasePlotWidget):
    """Interactive PyQtGraph Pie & Donut chart with Top-N grouping, explode, and custom colors."""

    kind = "pie"

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.plot_widget = pg.PlotWidget()
        configure_plot(self.plot_widget)
        layout.addWidget(self.plot_widget)

    def plot_data(self, df, cat_col, val_col=None, props=None):
        props = self._begin(props)
        try:
            self._render(df, cat_col, val_col, props)
        finally:
            self._finish()
            # Keep cartesian axes & grid hidden on pie chart
            pi = self.plot_widget.getPlotItem()
            for ax in ("bottom", "left", "top", "right"):
                pi.hideAxis(ax)
            self.plot_widget.showGrid(x=False, y=False)
            self.plot_widget.setAspectLocked(True, 1.0)

    def _render(self, df, cat_col, val_col, props):
        opts = self.config.options or {}
        labels, values, total = prepare_pie_data(df, cat_col, val_col, opts)
        if not labels or total <= 0:
            return

        if val_col and val_col != "None":
            self.auto.update(title=tr("plot.pie_title_val", val=val_col, cat=cat_col), x="", y="")
        else:
            self.auto.update(title=tr("plot.pie_title", cat=cat_col), x="", y="")

        hole = max(0.0, min(0.75, float(opts.get("hole_ratio", 0.0))))
        start_deg = float(opts.get("start_angle", 90.0))
        label_mode = opts.get("label_mode", "percent")
        explode_top = bool(opts.get("explode_top", False))

        fg = fg_color()
        bg_hex = self.config.figure.background or "#ffffff"
        border_pen = pg.mkPen(bg_hex, width=1.6)

        legend = self.plot_widget.addLegend() if self.config.legend.show else None
        if legend is not None:
            legend.clear()

        outer_r = 1.0
        inner_r = hole
        angle_deg = start_deg

        ordered_labels = ordered(labels, self.config)
        val_by_lbl = {l: v for l, v in zip(labels, values)}
        idx_by_lbl = {l: i for i, l in enumerate(labels)}

        for rank, lbl in enumerate(ordered_labels):
            val = val_by_lbl[lbl]
            span_deg = 360.0 * (val / total)
            s_style = get_series(self.config, lbl)
            if not s_style.visible:
                angle_deg -= span_deg
                continue

            qcol = QColor(get_cat_color(lbl, props, idx_by_lbl[lbl], alpha=255))
            dx, dy = 0.0, 0.0
            if explode_top and rank == 0 and len(ordered_labels) > 1:
                mid_rad = math.radians(angle_deg - span_deg / 2.0)
                dx = 0.08 * math.cos(mid_rad)
                dy = 0.08 * math.sin(mid_rad)

            # Build wedge/annulus path using smooth polygon sampling (exact in Qt data coords)
            steps = max(8, int(abs(span_deg) / 2.5))
            thetas = np.linspace(math.radians(angle_deg), math.radians(angle_deg - span_deg), steps)
            path = QPainterPath()
            if inner_r > 0.01:
                path.moveTo(dx + outer_r * math.cos(thetas[0]), dy + outer_r * math.sin(thetas[0]))
                for t in thetas[1:]:
                    path.lineTo(dx + outer_r * math.cos(t), dy + outer_r * math.sin(t))
                for t in thetas[::-1]:
                    path.lineTo(dx + inner_r * math.cos(t), dy + inner_r * math.sin(t))
                path.closeSubpath()
            else:
                path.moveTo(dx, dy)
                for t in thetas:
                    path.lineTo(dx + outer_r * math.cos(t), dy + outer_r * math.sin(t))
                path.closeSubpath()

            item = QGraphicsPathItem(path)
            item.setBrush(QBrush(qcol))
            item.setPen(border_pen)
            self.plot_widget.addItem(item)

            if legend is not None:
                # Lightweight dummy item for legend swatch
                dummy = pg.ScatterPlotItem([], [], symbol="s", size=10, brush=pg.mkBrush(qcol), pen=pg.mkPen(qcol))
                legend.addItem(dummy, s_style.label or lbl)

            # Slice label
            pct = 100.0 * val / total
            if label_mode != "none" and pct >= 2.5:
                mid_rad = math.radians(angle_deg - span_deg / 2.0)
                lbl_r = (outer_r + inner_r) * 0.52 if inner_r > 0.1 else 0.68
                if pct < 6.0:
                    lbl_r = 1.12
                if label_mode == "value":
                    txt = f"{val:.4g}"
                elif label_mode == "name_percent":
                    txt = f"{lbl}\n{pct:.1f}%"
                else:
                    txt = f"{pct:.1f}%"

                # Contrast-aware text color inside slice vs outside
                if lbl_r <= outer_r:
                    lum = 0.299 * qcol.red() + 0.587 * qcol.green() + 0.114 * qcol.blue()
                    tcol = QColor("#111111") if lum > 150 else QColor("#ffffff")
                else:
                    tcol = fg
                ti = pg.TextItem(txt, color=tcol, anchor=(0.5, 0.5))
                ti.setPos(dx + lbl_r * math.cos(mid_rad), dy + lbl_r * math.sin(mid_rad))
                self.plot_widget.addItem(ti)

            angle_deg -= span_deg

        # Center total label for Donut mode
        if inner_r >= 0.25:
            center_txt = pg.TextItem(f"{tr('pivot.total')}\n{total:.4g}", color=fg, anchor=(0.5, 0.5))
            f = QFont()
            f.setBold(True)
            f.setPointSize(10)
            center_txt.setFont(f)
            center_txt.setPos(0.0, 0.0)
            self.plot_widget.addItem(center_txt)

        self.plot_widget.setXRange(-1.45, 1.45, padding=0.02)
        self.plot_widget.setYRange(-1.35, 1.35, padding=0.02)
        self.last_categories = list(labels)


# ------------------------------------------------------------------ Radar / Spider Plot Widget
class RadarPlotWidget(BasePlotWidget):
    """Interactive PyQtGraph Radar / Spider chart comparing multiple numeric variables across groups."""

    kind = "radar"

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.plot_widget = pg.PlotWidget()
        configure_plot(self.plot_widget)
        layout.addWidget(self.plot_widget)

    def plot_data(self, df, num_cols, color_col=None, props=None):
        props = self._begin(props)
        try:
            self._render(df, num_cols, color_col, props)
        finally:
            self._finish()
            pi = self.plot_widget.getPlotItem()
            for ax in ("bottom", "left", "top", "right"):
                pi.hideAxis(ax)
            self.plot_widget.showGrid(x=False, y=False)
            self.plot_widget.setAspectLocked(True, 1.0)

    def _render(self, df, num_cols, color_col, props):
        opts = self.config.options or {}
        axes, series_list = prepare_radar_data(df, num_cols, color_col, opts)
        if len(axes) < 3 or not series_list:
            return

        if color_col and color_col != "None":
            self.auto.update(title=tr("plot.radar_title_grp", grp=color_col), x="", y="")
        else:
            self.auto.update(title=tr("plot.radar_title"), x="", y="")

        n = len(axes)
        angles = np.linspace(math.pi / 2.0, math.pi / 2.0 - 2.0 * math.pi, n, endpoint=False)
        rings = max(2, min(8, int(opts.get("grid_rings", 5))))
        fill_alpha = int(max(0.0, min(0.9, float(opts.get("fill_alpha", 0.25)))) * 255)
        line_w = float(opts.get("line_width", 2.2))
        show_markers = bool(opts.get("show_markers", True))
        show_values = bool(opts.get("show_values", False))

        fg = fg_color()
        grid_pen = pg.mkPen(QColor(170, 175, 185, 140), width=1.0, style=Qt.PenStyle.DashLine)
        outer_pen = pg.mkPen(QColor(130, 135, 145, 180), width=1.2)

        # Draw concentric polygon grid rings
        for k in range(1, rings + 1):
            r = k / rings
            xs = [r * math.cos(a) for a in angles] + [r * math.cos(angles[0])]
            ys = [r * math.sin(a) for a in angles] + [r * math.sin(angles[0])]
            self.plot_widget.plot(xs, ys, pen=outer_pen if k == rings else grid_pen)
            # Ring % label along top spoke
            tick_lbl = pg.TextItem(f"{int(round(r * 100))}%", color=QColor(120, 125, 135), anchor=(0.5, 1.0))
            tick_lbl.setPos(0.06, r)
            self.plot_widget.addItem(tick_lbl)

        # Draw radial spokes & axis titles
        for a, name in zip(angles, axes):
            self.plot_widget.plot([0.0, math.cos(a)], [0.0, math.sin(a)], pen=grid_pen)
            ca, sa = math.cos(a), math.sin(a)
            anchor_x = 0.5 if abs(ca) < 0.25 else (0.0 if ca > 0 else 1.0)
            anchor_y = 0.5 if abs(sa) < 0.25 else (1.0 if sa > 0 else 0.0)
            lbl = pg.TextItem(str(name), color=fg, anchor=(anchor_x, anchor_y))
            f = QFont()
            f.setBold(True)
            lbl.setFont(f)
            lbl.setPos(1.12 * ca, 1.12 * sa)
            self.plot_widget.addItem(lbl)

        legend = self.plot_widget.addLegend() if self.config.legend.show else None
        if legend is not None:
            legend.clear()
        grp_names = [g for g, _, _ in series_list]
        ordered_grps = ordered(grp_names, self.config)
        data_by_grp = {g: (nv, rv) for g, nv, rv in series_list}
        idx_by_grp = {g: i for i, g in enumerate(grp_names)}

        for g in ordered_grps:
            s_style = get_series(self.config, g)
            if not s_style.visible:
                continue
            norm_vals, raw_vals = data_by_grp[g]
            qcol = QColor(get_cat_color(g, props, idx_by_grp[g], alpha=255))

            xs = [float(v) * math.cos(a) for v, a in zip(norm_vals, angles)]
            ys = [float(v) * math.sin(a) for v, a in zip(norm_vals, angles)]

            # Filled polygon
            if fill_alpha > 0:
                path = QPainterPath()
                path.moveTo(xs[0], ys[0])
                for x, y in zip(xs[1:], ys[1:]):
                    path.lineTo(x, y)
                path.closeSubpath()
                fill_col = QColor(qcol)
                fill_col.setAlpha(fill_alpha)
                poly = QGraphicsPathItem(path)
                poly.setBrush(QBrush(fill_col))
                poly.setPen(QPen(Qt.PenStyle.NoPen))
                self.plot_widget.addItem(poly)

            # Closed outline + optional markers
            curve = self.plot_widget.plot(
                xs + [xs[0]], ys + [ys[0]],
                pen=pg.mkPen(qcol, width=line_w),
                symbol="o" if show_markers else None,
                symbolSize=7,
                symbolBrush=pg.mkBrush(qcol),
                symbolPen=pg.mkPen("#ffffff", width=1.0),
                name=s_style.label or g,
            )
            if legend is not None and not curve.name():
                legend.addItem(curve, s_style.label or g)

            if show_values:
                for x, y, rv in zip(xs, ys, raw_vals):
                    ti = pg.TextItem(f"{rv:.3g}", color=qcol, anchor=(0.5, 1.1))
                    ti.setPos(x, y)
                    self.plot_widget.addItem(ti)

        self.plot_widget.setXRange(-1.55, 1.55, padding=0.02)
        self.plot_widget.setYRange(-1.45, 1.45, padding=0.02)
        self.last_categories = list(grp_names)
