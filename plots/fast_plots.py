import pyqtgraph as pg
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QListWidgetItem
import numpy as np
import pandas as pd

from plots.base_plot import BasePlotWidget
from plots.plot_utils import FormattedAxisItem, add_limit_lines, get_cat_color
from plots.style.series import (get_series, series_label, ordered, with_alpha, marker_symbol,
                                is_continuous_color, colormap_name)

class ScatterPlotWidget(BasePlotWidget):
    kind = 'scatter'
    log_axes = ('x', 'y')

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        self.axis_x = FormattedAxisItem(orientation='bottom', decimals=0)
        self.axis_y = FormattedAxisItem(orientation='left', decimals=0)
        self.axis_y2 = FormattedAxisItem(orientation='right', decimals=0)
        self.plot_widget = pg.PlotWidget(axisItems={'bottom': self.axis_x, 'left': self.axis_y, 'right': self.axis_y2})
        self.plot_widget.getAxis('right').setStyle(showValues=False)
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        self.layout.addWidget(self.plot_widget, stretch=1)
        
        self.legend = None
        self.regression_line = None
        
    def _clear_legend(self):
        if self.legend is not None:
            self.plot_widget.removeItem(self.legend)
            self.legend = None
            
    def _clear_regression(self):
        if self.regression_line is not None:
            self.plot_widget.removeItem(self.regression_line)
            self.regression_line = None
            
    def get_discrete_colors(self, num_colors):
        """Generates a list of QColors for categorical data."""
        import matplotlib as mpl
        cmap = mpl.colormaps['tab10']
        colors = []
        for i in range(num_colors):
            rgba = cmap(i % 10)
            colors.append(pg.mkColor(int(rgba[0]*255), int(rgba[1]*255), int(rgba[2]*255), 180))
        return colors
        
    def _clear_limits(self):
        if hasattr(self, 'limit_upper_line') and self.limit_upper_line is not None:
            self.plot_widget.removeItem(self.limit_upper_line)
            self.limit_upper_line = None
        if hasattr(self, 'limit_lower_line') and self.limit_lower_line is not None:
            self.plot_widget.removeItem(self.limit_lower_line)
            self.limit_lower_line = None

    def _compute_sizes(self, valid_df, opts, default_size):
        size_col = opts.get("size_col")
        if size_col and size_col != "None" and size_col in valid_df.columns:
            vals = valid_df[size_col].to_numpy(dtype=float)
            lo, hi = float(np.nanmin(vals)), float(np.nanmax(vals))
            smin = float(opts.get("size_min", 4))
            smax = float(opts.get("size_max", 24))
            if smax < smin:
                smin, smax = smax, smin
            if hi <= lo:
                return np.full(len(vals), (smin + smax) / 2.0)
            norm = np.clip((vals - lo) / (hi - lo), 0.0, 1.0)
            return smin + norm * (smax - smin)
        return default_size

    @staticmethod
    def _apply_jitter(vals, amount, seed):
        if not amount or amount <= 0 or len(vals) == 0:
            return vals
        arr = np.asarray(vals, dtype=float)
        span = float(np.nanstd(arr)) or float(np.nanmax(arr) - np.nanmin(arr)) or 1.0
        rng = np.random.default_rng(seed)
        return arr + rng.uniform(-amount * span, amount * span, size=len(arr))

    def _render_continuous(self, valid_df, x_vals, y_vals, color_col, props, sizes, marker, alpha_int, edge_pen):
        """Single series whose points are colored by a numeric column (with a colorbar)."""
        cc = self.config.color
        values = valid_df[color_col].to_numpy(dtype=float)
        vmin = cc.vmin if cc.vmin is not None else float(np.nanmin(values))
        vmax = cc.vmax if cc.vmax is not None else float(np.nanmax(values))
        if vmax <= vmin:
            vmax = vmin + 1.0
        cmap = pg.colormap.get(colormap_name(self.config), source="matplotlib")
        norm = np.clip((values - vmin) / (vmax - vmin), 0.0, 1.0)
        colors = cmap.mapToQColor(norm)
        for c in colors:
            c.setAlpha(alpha_int)
        brushes = [pg.mkBrush(c) for c in colors]
        self.plot_widget.plot(x_vals, y_vals, pen=None, symbol=marker,
                              symbolSize=sizes, symbolBrush=brushes,
                              symbolPen=edge_pen)
        self.set_colorbar(colormap_name(self.config), vmin, vmax, cc.label or color_col)

    def _render_y2(self, df, x_col, y2_col, props):
        sub = df[[x_col, y2_col]].dropna()
        if sub.empty:
            return
        x_vals = sub[x_col].to_numpy(dtype=float)
        y_vals = sub[y2_col].to_numpy(dtype=float)
        if self.is_log('x'):
            mask = x_vals > 0
            x_vals = np.log10(x_vals[mask])
            y_vals = y_vals[mask]
        if len(x_vals) == 0:
            return
        st = self.config.y2_style
        color = with_alpha(pg.mkColor(self.config.y2_color), st, 255)
        size = st.marker_size or props.get('point_size', 5)
        label = st.label or f"{y2_col} (Y2)"
        self.add_y2_plot(x_vals, y_vals, name=label, pen=None,
                         symbol=marker_symbol(st) or 't', symbolSize=size,
                         symbolBrush=pg.mkBrush(color), symbolPen=pg.mkPen(color))
        self.auto['y2'] = y2_col

    def plot_data(self, df, x_col, y_col, color_col=None, props=None):
        """Plots the scatter data. Very fast even with many points."""
        props = self._begin(props)
        try:
            self._render(df, x_col, y_col, color_col, props)
        finally:
            self._finish()

    def _render(self, df, x_col, y_col, color_col, props):
        if x_col not in df.columns or y_col not in df.columns:
            return

        opts = self.config.options or {}
        size_col = opts.get("size_col")
        label_col = opts.get("label_col")

        cols_to_extract = [x_col, y_col]
        if color_col and color_col != "None" and color_col in df.columns and color_col not in cols_to_extract:
            cols_to_extract.append(color_col)
        if size_col and size_col != "None" and size_col in df.columns and size_col not in cols_to_extract:
            cols_to_extract.append(size_col)
        if label_col and label_col != "None" and label_col in df.columns and label_col not in cols_to_extract:
            cols_to_extract.append(label_col)

        # Drop NaNs for plotting
        valid_df = df[cols_to_extract].dropna()
        if valid_df.empty:
            return

        x_data = valid_df[x_col].to_numpy(dtype=float)
        y_data = valid_df[y_col].to_numpy(dtype=float)
        x_plot = self._apply_jitter(x_data, opts.get("jitter_x", 0.0), seed=42)
        y_plot = self._apply_jitter(y_data, opts.get("jitter_y", 0.0), seed=43)

        default_size = props.get('point_size', 5)
        sizes = self._compute_sizes(valid_df, opts, default_size)
        base_marker = opts.get("marker", "o") or "o"
        alpha_int = int(round(float(opts.get("alpha", 1.0)) * 255))
        from plots.plot_utils import fg_color
        edge_pen = pg.mkPen(fg_color(), width=1) if opts.get("edge", False) else pg.mkPen(None)

        title = f'{y_col} vs {x_col}'
        if color_col and color_col != "None":
            title += f' (Color: {color_col})'
        self.auto.update(title=title, x=x_col, y=y_col)

        y2_col = props.get('y2_col')
        has_y2 = bool(y2_col and y2_col != "None" and y2_col in df.columns)

        c_base = pg.mkColor(props.get('color_base', '#1f77b4'))
        c_base.setAlpha(alpha_int)

        continuous = bool(color_col and color_col != "None" and color_col in valid_df.columns
                          and is_continuous_color(valid_df[color_col], self.config))
        if continuous:
            self._clear_legend()
            self._render_continuous(valid_df, x_plot, y_plot, color_col, props, sizes, base_marker, alpha_int, edge_pen)
        elif color_col and color_col != "None" and color_col in valid_df.columns:
            unique_cats = valid_df[color_col].unique()

            self._clear_legend()
            self.legend = self.plot_widget.addLegend(offset=(10, 10))

            default_idx = {c: i for i, c in enumerate(unique_cats)}
            for cat in ordered(unique_cats, self.config):
                st = get_series(self.config, cat)
                if not st.visible:
                    continue
                mask = (valid_df[color_col] == cat).to_numpy()
                color = with_alpha(get_cat_color(cat, props, default_idx[cat], alpha_int), st, alpha_int)
                brush = pg.mkBrush(color)
                cat_sizes = sizes[mask] if isinstance(sizes, np.ndarray) else (st.marker_size or default_size)
                pen_s = edge_pen if opts.get("edge", False) else pg.mkPen(color)

                self.plot_widget.plot(x_plot[mask], y_plot[mask],
                                      pen=None, symbol=marker_symbol(st, default=base_marker) or base_marker, symbolSize=cat_sizes,
                                      symbolBrush=brush, symbolPen=pen_s,
                                      name=series_label(self.config, cat))
        else:
            self._clear_legend()
            if has_y2:
                self.legend = self.plot_widget.addLegend(offset=(10, 10))

            brush = pg.mkBrush(c_base)
            self.plot_widget.plot(x_plot, y_plot,
                                  pen=None, symbol=base_marker, symbolSize=sizes,
                                  symbolBrush=brush, symbolPen=edge_pen if opts.get("edge", False) else pg.mkPen(c_base),
                                  name=y_col if has_y2 else None)

        if label_col and label_col != "None" and label_col in valid_df.columns:
            fg = fg_color()
            max_labels = min(len(valid_df), 200)
            lbls = valid_df[label_col].iloc[:max_labels].astype(str).tolist()
            for idx_lbl, txt in enumerate(lbls):
                t = pg.TextItem(txt, color=fg, anchor=(0, 1))
                t.setPos(float(x_plot[idx_lbl]), float(y_plot[idx_lbl]))
                self.plot_widget.addItem(t)

        # Register points for fast hover readout and click-to-highlight in DataTableView
        if not (self.is_log('x') or self.is_log('y')):
            hover_labels = None
            if color_col and color_col != "None" and color_col in valid_df.columns:
                hover_labels = valid_df[color_col].astype(str).tolist()
            row_positions = df.index.get_indexer(valid_df.index)
            self.ensure_interactivity().set_hover_data(x_plot, y_plot, labels=hover_labels, row_indices=row_positions)

        if has_y2:
            self._render_y2(df, x_col, y2_col, props)

        add_limit_lines(self.plot_widget, props, 'horizontal', log=self.is_log('y'))

        # Trendlines (advanced or legacy linear_regression) and confidence ellipses
        log_on = self.is_log('x') or self.is_log('y')
        trend_kind = opts.get("trendline", "none")
        if trend_kind == "none" and props.get('linear_regression', False):
            trend_kind = "linear"
        trend_ci = bool(opts.get("trend_ci", False))
        trend_per_group = bool(opts.get("trend_per_group", False))
        show_ellipse = bool(opts.get("conf_ellipse", False))

        if (trend_kind != "none" or show_ellipse) and not log_on:
            if pd.api.types.is_numeric_dtype(df[x_col]) and pd.api.types.is_numeric_dtype(df[y_col]):
                from PyQt6.QtCore import Qt
                from plots.stats_overlays import fit_trendline, confidence_ellipse

                def _draw_trend(tx, ty, color, show_in_title=False):
                    res = fit_trendline(tx, ty, trend_kind)
                    if res is None:
                        return
                    if trend_ci and res["lo"] is not None and res["hi"] is not None:
                        fc = pg.mkColor(color); fc.setAlpha(45)
                        c_lo = pg.PlotCurveItem(x=res["x"], y=res["lo"], pen=pg.mkPen(None))
                        c_hi = pg.PlotCurveItem(x=res["x"], y=res["hi"], pen=pg.mkPen(None))
                        self.plot_widget.addItem(pg.FillBetweenItem(c_lo, c_hi, brush=pg.mkBrush(fc)))
                    self.regression_line = pg.PlotCurveItem(
                        x=res["x"], y=res["y"], pen=pg.mkPen(color, width=2.5, style=Qt.PenStyle.DashLine))
                    self.plot_widget.addItem(self.regression_line)
                    if show_in_title:
                        r2_str = f"  (R² = {res['r2']:.3g})" if res["r2"] is not None else ""
                        self.auto['title_suffix'] = f"Reg: {res['eq']}{r2_str}"

                def _draw_ellipse(ex_x, ex_y, color):
                    ell = confidence_ellipse(ex_x, ex_y, 0.95)
                    if ell is None:
                        return
                    ec = pg.mkColor(color); ec.setAlpha(200)
                    self.plot_widget.addItem(pg.PlotCurveItem(
                        x=ell[0], y=ell[1], pen=pg.mkPen(ec, width=1.8, style=Qt.PenStyle.DotLine)))

                is_cat_color = bool(color_col and color_col != "None" and color_col in valid_df.columns and not continuous)
                if trend_kind != "none":
                    if trend_per_group and is_cat_color:
                        unique_cats = valid_df[color_col].unique()
                        default_idx = {c: i for i, c in enumerate(unique_cats)}
                        for cat in ordered(unique_cats, self.config):
                            if not get_series(self.config, cat).visible:
                                continue
                            mask = (valid_df[color_col] == cat).to_numpy()
                            _draw_trend(x_data[mask], y_data[mask], get_cat_color(cat, props, default_idx[cat], 255))
                    else:
                        _draw_trend(x_data, y_data, '#d62728', show_in_title=True)

                if show_ellipse:
                    if is_cat_color:
                        unique_cats = valid_df[color_col].unique()
                        default_idx = {c: i for i, c in enumerate(unique_cats)}
                        for cat in ordered(unique_cats, self.config):
                            if not get_series(self.config, cat).visible:
                                continue
                            mask = (valid_df[color_col] == cat).to_numpy()
                            _draw_ellipse(x_data[mask], y_data[mask], get_cat_color(cat, props, default_idx[cat], 255))
                    else:
                        _draw_ellipse(x_data, y_data, props.get('color_base', '#1f77b4'))

        # Auto range (explicit axis limits from the style config are applied afterwards)
        self.plot_widget.autoRange()
