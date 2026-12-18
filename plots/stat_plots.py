import pyqtgraph as pg
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QTextBrowser
from PyQt6.QtCore import Qt
import pandas as pd
import numpy as np

from plots.base_plot import BasePlotWidget
from utils.i18n import tr
from plots.style.series import get_series, series_label, ordered, with_alpha, marker_symbol, qt_line_style
from plots.plot_utils import (TAB10_COLORS, get_color, get_cat_color, fg_color, configure_plot,
                              FormattedAxisItem, add_limit_lines, box_stats)

class HistogramWidget(BasePlotWidget):
    kind = 'hist'

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Custom axes
        self.axis_x = FormattedAxisItem(orientation='bottom')
        self.axis_y = FormattedAxisItem(orientation='left')
        self.axis_y2 = FormattedAxisItem(orientation='right')
        self.plot_widget = pg.PlotWidget(axisItems={'bottom': self.axis_x, 'left': self.axis_y, 'right': self.axis_y2})
        configure_plot(self.plot_widget)
        
        self.browser = QTextBrowser()
        self.browser.setMaximumWidth(400)
        
        self.splitter.addWidget(self.plot_widget)
        self.splitter.addWidget(self.browser)
        self.splitter.setSizes([700, 300])
        self.layout.addWidget(self.splitter)
        
    def plot_data(self, df, x_col, hue_col=None, props=None):
        props = self._begin(props)
        try:
            self._render(df, x_col, hue_col, props)
        finally:
            self._finish()

    def _render(self, df, x_col, hue_col, props):
        # Reset axis state possibly left by a previous (categorical) plot
        self.axis_x.is_categorical = False
        self.plot_widget.getAxis('bottom').setTicks(None)
        
        if not x_col or x_col == "None" or x_col not in df.columns:
            self.browser.setHtml("<h3 style='color:gray; font-family:sans-serif;'>Select a variable in 'X Axis' to see its statistics.</h3>")
            return
            
        data = df[x_col]
        html = f"<div style='font-family:sans-serif; padding:10px;'>"
        html += f"<h2>Stats: <span style='color:#2980b9;'>{x_col}</span></h2>"
        html += "<table border='1' cellspacing='0' cellpadding='8' style='border-collapse: collapse; width:100%;'>"
        
        if pd.api.types.is_numeric_dtype(data):
            stats = {
                "Count": data.count(), "Nulls": data.isna().sum(),
                "Mean": data.mean(), "Median": data.median(),
                "Std Dev": data.std(), "Min": data.min(),
                "25% (Q1)": data.quantile(0.25), "75% (Q3)": data.quantile(0.75),
                "Max": data.max(), "Skew": data.skew(), "Kurtosis": data.kurtosis()
            }
            for k, v in stats.items():
                val_str = f"{v:.5g}" if isinstance(v, (float, np.floating)) else str(v)
                html += f"<tr><td><b>{k}</b></td><td>{val_str}</td></tr>"
        else:
            stats = {
                "Count": data.count(), "Nulls": data.isna().sum(),
                "Unique": data.nunique(), 
                "Top": data.mode().iloc[0] if not data.mode().empty else "N/A",
                "Freq": data.value_counts().iloc[0] if not data.value_counts().empty else "N/A"
            }
            for k, v in stats.items():
                html += f"<tr><td><b>{k}</b></td><td>{v}</td></tr>"
                
            html += "</table><br/><h3>Top Values</h3>"
            html += "<table border='1' cellspacing='0' cellpadding='8' style='border-collapse: collapse; width:100%;'>"
            html += "<tr><th>Value</th><th>Count</th></tr>"
            for val, count in data.value_counts().head(10).items():
                html += f"<tr><td>{val}</td><td>{count}</td></tr>"
        html += "</table></div>"
        self.browser.setHtml(html)
        
        cols = [x_col]
        if hue_col and hue_col != "None" and hue_col in df.columns:
            cols.append(hue_col)
        valid_df = df[cols].dropna()
        if valid_df.empty: return
        
        opts = self.config.options or {}
        bin_method = opts.get("bin_method", "auto")
        n_bins = int(opts.get("bins", 20))
        norm = opts.get("norm", "count")
        fit = opts.get("fit", "none")
        hist_mode = opts.get("hist_mode", "overlay")
        bar_edge = opts.get("bar_edge", True)
        edge_pen = pg.mkPen(fg_color(), width=1) if bar_edge else pg.mkPen(None)

        y_labels = {
            "count": tr("plot.count"),
            "percent": tr("plot.percent"),
            "density": tr("plot.density"),
            "cumulative": tr("plot.cumulative"),
        }
        self.auto.update(title=tr("plot.hist_title", col=x_col), x=x_col, y=y_labels.get(norm, tr("plot.count")))
        
        hue_val = hue_col if hue_col and hue_col != "None" else None

        def _compute_hist(values, edges):
            counts_h, bin_edges = np.histogram(values, bins=edges)
            widths = np.diff(bin_edges)
            total = max(1, len(values))
            if norm == "percent":
                h = counts_h / total * 100.0
            elif norm == "density":
                h = counts_h / (total * widths)
            elif norm == "cumulative":
                h = np.cumsum(counts_h) / total * 100.0
            else:
                h = counts_h.astype(float)
            return h, bin_edges

        def _draw_fit(values, bin_edges, curve_color):
            if fit == "none" or len(values) < 2:
                return
            arr = np.asarray(values, dtype=float)
            sd = float(np.std(arr, ddof=1))
            if sd <= 0:
                return
            xs = np.linspace(float(bin_edges[0]), float(bin_edges[-1]), 200)
            avg_w = float(np.mean(np.diff(bin_edges)))
            n_tot = len(arr)
            try:
                if fit == "normal":
                    from scipy.stats import norm as sp_norm
                    mu = float(np.mean(arr))
                    if norm == "cumulative":
                        ys = sp_norm.cdf(xs, mu, sd) * 100.0
                    else:
                        pdf = sp_norm.pdf(xs, mu, sd)
                        if norm == "density":
                            ys = pdf
                        elif norm == "percent":
                            ys = pdf * avg_w * 100.0
                        else:
                            ys = pdf * avg_w * n_tot
                elif fit == "kde":
                    from scipy.stats import gaussian_kde
                    kde = gaussian_kde(arr)
                    pdf = kde(xs)
                    if norm == "cumulative":
                        dx = xs[1] - xs[0]
                        ys = np.cumsum(pdf) * dx * 100.0
                        if ys[-1] > 0:
                            ys = ys / ys[-1] * 100.0
                    elif norm == "density":
                        ys = pdf
                    elif norm == "percent":
                        ys = pdf * avg_w * 100.0
                    else:
                        ys = pdf * avg_w * n_tot
                else:
                    return
                c = pg.mkColor(curve_color); c.setAlpha(255)
                self.plot_widget.addItem(pg.PlotCurveItem(x=xs, y=ys, pen=pg.mkPen(c, width=2.5)))
            except Exception:
                pass
        
        if pd.api.types.is_numeric_dtype(valid_df[x_col]):
            # Common bin edges across groups
            bin_spec = n_bins if bin_method == "fixed" else bin_method
            common_edges = np.histogram_bin_edges(valid_df[x_col].to_numpy(dtype=float), bins=bin_spec)
            if hue_val:
                self.plot_widget.addLegend()
                groups = dict(list(valid_df.groupby(hue_val)))
                default_idx = {c: i for i, c in enumerate(groups)}
                alpha_def = int(round(opts["bar_alpha"] * 255)) if "bar_alpha" in opts else 150
                vis_names = [n for n in ordered(groups, self.config) if get_series(self.config, n).visible]
                n_vis = max(1, len(vis_names))
                base_stack = np.zeros(len(common_edges) - 1, dtype=float)
                for idx_v, name in enumerate(vis_names):
                    st = get_series(self.config, name)
                    vals = groups[name][x_col].to_numpy(dtype=float)
                    y, x = _compute_hist(vals, common_edges)
                    color = with_alpha(get_cat_color(name, props, default_idx[name], alpha_def), st, alpha_def)
                    if hist_mode == "stacked":
                        bg = pg.BarGraphItem(x0=x[:-1], x1=x[1:], y0=base_stack.copy(), y1=base_stack + y,
                                             brush=color, pen=edge_pen, name=series_label(self.config, name))
                        base_stack = base_stack + y
                    elif hist_mode == "dodged":
                        bw = np.diff(x) / n_vis
                        x0_d = x[:-1] + idx_v * bw
                        bg = pg.BarGraphItem(x0=x0_d, x1=x0_d + bw, height=y,
                                             brush=color, pen=edge_pen, name=series_label(self.config, name))
                    else:
                        bg = pg.BarGraphItem(x0=x[:-1], x1=x[1:], height=y,
                                             brush=color, pen=edge_pen, name=series_label(self.config, name))
                    self.plot_widget.addItem(bg)
                    if hist_mode != "stacked":
                        _draw_fit(vals, common_edges, color)
            else:
                vals = valid_df[x_col].to_numpy(dtype=float)
                y, x = _compute_hist(vals, common_edges)
                base = pg.mkColor(props.get('color_base', '#1f77b4'))
                alpha_def = int(round(opts["bar_alpha"] * 255)) if "bar_alpha" in opts else 180
                base.setAlpha(alpha_def)
                bg = pg.BarGraphItem(x0=x[:-1], x1=x[1:], height=y, brush=base, pen=edge_pen)
                self.plot_widget.addItem(bg)
                _draw_fit(vals, common_edges, props.get('color_upper', '#d62728'))
            add_limit_lines(self.plot_widget, props, 'vertical')

            # Minitab-style Process Capability (Cp, Cpk, Pp, Ppk, Cpm) when LSL / USL are set
            from plots.plot_utils import _parse_limit
            lsl = _parse_limit(props.get('limit_lower', ''))
            if lsl is None:
                lsl = _parse_limit(opts.get('lsl', ''))
                if lsl is not None:
                    self.plot_widget.addItem(pg.InfiniteLine(pos=lsl, angle=90, pen=pg.mkPen('#FF0000', width=2, style=Qt.PenStyle.DashLine)))
            usl = _parse_limit(props.get('limit_upper', ''))
            if usl is None:
                usl = _parse_limit(opts.get('usl', ''))
                if usl is not None:
                    self.plot_widget.addItem(pg.InfiniteLine(pos=usl, angle=90, pen=pg.mkPen('#FF0000', width=2, style=Qt.PenStyle.DashLine)))
            target = _parse_limit(opts.get('target', ''))
            if target is not None:
                tline = pg.InfiniteLine(pos=target, angle=90,
                                        pen=pg.mkPen('#2ca02c', width=2, style=Qt.PenStyle.DotLine),
                                        label="Target", labelOpts={"position": 0.9, "color": "#2ca02c"})
                self.plot_widget.addItem(tline)
            if opts.get("shade_spec", False) and lsl is not None and usl is not None and lsl < usl:
                reg = pg.LinearRegionItem(values=(lsl, usl), orientation="vertical",
                                          brush=pg.mkBrush(46, 204, 113, 35), pen=pg.mkPen(None), movable=False)
                reg.setZValue(-10)
                self.plot_widget.addItem(reg)
            if opts.get("show_capability", True) and (lsl is not None or usl is not None):
                from plots.stats_overlays import capability_stats, capability_summary_text, capability_html_table
                cap = capability_stats(valid_df[x_col].to_numpy(dtype=float), lsl=lsl, usl=usl, target=target)
                if cap is not None:
                    self.browser.setHtml(html.replace("</div>", capability_html_table(cap) + "</div>"))
                    fg = fg_color()
                    bg_c = pg.mkColor(pg.getConfigOption("background")); bg_c.setAlpha(215)
                    box_txt = pg.TextItem(capability_summary_text(cap), color=fg,
                                          border=pg.mkPen(fg, width=1), fill=pg.mkBrush(bg_c), anchor=(1.0, 0.0))
                    # Place in upper-right corner of the data range
                    y_top = float(np.max(y)) if 'y' in locals() and len(y) else 1.0
                    box_txt.setPos(float(common_edges[-1]), y_top)
                    box_txt.setZValue(60)
                    self.plot_widget.addItem(box_txt)
        else:
            # Categorical histogram (Bar chart basically)
            # Disable formatted axis for categorical
            self.axis_x.is_categorical = True
            if hue_val:
                self.plot_widget.addLegend()
                counts = valid_df.groupby([x_col, hue_val]).size().unstack(fill_value=0)
                cats = list(counts.index)
                cats_str = [str(c) for c in cats]
                x_ticks = [list(enumerate(cats_str))]
                self.plot_widget.getAxis('bottom').setTicks(x_ticks)
                
                n_hues = len(counts.columns)
                width = 0.8 / n_hues
                default_idx = {c: i for i, c in enumerate(counts.columns)}
                for pos, hue in enumerate(ordered(counts.columns, self.config)):
                    st = get_series(self.config, hue)
                    if not st.visible:
                        continue
                    x_pos = np.arange(len(cats)) + (pos - n_hues/2 + 0.5) * width
                    color = with_alpha(get_cat_color(hue, props, default_idx[hue]), st, 200)
                    bg = pg.BarGraphItem(x=x_pos, height=counts[hue].values, width=width, brush=color,
                                         name=series_label(self.config, hue))
                    self.plot_widget.addItem(bg)
            else:
                counts = valid_df[x_col].value_counts()
                cats = list(counts.index)
                cats_str = [str(c) for c in cats]
                x_ticks = [list(enumerate(cats_str))]
                self.plot_widget.getAxis('bottom').setTicks(x_ticks)
                bg = pg.BarGraphItem(x=np.arange(len(cats)), height=counts.values, width=0.6, brush=pg.mkColor(props.get('color_base', '#1f77b4')))
                self.plot_widget.addItem(bg)

class BoxPlotWidget(BasePlotWidget):
    kind = 'box'

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.axis_x = FormattedAxisItem(orientation='bottom')
        self.axis_y = FormattedAxisItem(orientation='left')
        self.axis_y2 = FormattedAxisItem(orientation='right')
        self.plot_widget = pg.PlotWidget(axisItems={'bottom': self.axis_x, 'left': self.axis_y, 'right': self.axis_y2})
        configure_plot(self.plot_widget)
        self.layout.addWidget(self.plot_widget)
        self.row_header_label = None

    # ------------------------------------------------------------------ drawing
    def _draw_box(self, pos, data, width, color, props, dec_v, name=None, opts=None):
        """Draws a single box (vertical or horizontal) with whiskers, optional points, mean marker and labels."""
        opts = opts or {}
        whisker_mode = opts.get("whisker_mode", "1.5*IQR")
        horizontal = bool(opts.get("horizontal", False))
        show_outliers = opts.get("show_outliers", True)
        show_points = opts.get("show_points", False)
        mean_marker = opts.get("mean_marker", False)
        show_n = opts.get("show_n", False)

        s = box_stats(data, whisker_mode=whisker_mode)
        fg = fg_color()
        half, cap = width / 2.0, width / 4.0

        if horizontal:
            self.plot_widget.addItem(pg.BarGraphItem(y=[pos], x0=[s['q1']], x1=[s['q3']], height=width,
                                                     brush=color, pen=pg.mkPen(fg), name=name))
            self.plot_widget.addItem(pg.PlotCurveItem(x=[s['med'], s['med']], y=[pos - half, pos + half],
                                                      pen=pg.mkPen(fg, width=2)))
            wx = [s['min_val'], s['q1'], s['q3'], s['max_val'],
                  s['min_val'], s['min_val'], s['max_val'], s['max_val']]
            wy = [pos, pos, pos, pos, pos - cap, pos + cap, pos - cap, pos + cap]
            self.plot_widget.addItem(pg.PlotCurveItem(x=wx, y=wy, pen=pg.mkPen(fg), connect='pairs'))
        else:
            self.plot_widget.addItem(pg.BarGraphItem(x=[pos], y0=[s['q1']], y1=[s['q3']], width=width,
                                                     brush=color, pen=pg.mkPen(fg), name=name))
            self.plot_widget.addItem(pg.PlotCurveItem(x=[pos - half, pos + half], y=[s['med'], s['med']],
                                                      pen=pg.mkPen(fg, width=2)))
            wx = [pos, pos, pos, pos, pos - cap, pos + cap, pos - cap, pos + cap]
            wy = [s['min_val'], s['q1'], s['q3'], s['max_val'],
                  s['min_val'], s['min_val'], s['max_val'], s['max_val']]
            self.plot_widget.addItem(pg.PlotCurveItem(x=wx, y=wy, pen=pg.mkPen(fg), connect='pairs'))

        if show_points and len(data) > 0:
            rng = np.random.default_rng(int(abs(pos * 1000)) + 17)
            pts = np.asarray(data, dtype=float)
            if len(pts) > 1000:
                pts = rng.choice(pts, size=1000, replace=False)
            jitter = pos + rng.uniform(-half * 0.65, half * 0.65, size=len(pts))
            pt_col = pg.mkColor(fg); pt_col.setAlpha(110)
            px, py = (pts, jitter) if horizontal else (jitter, pts)
            self.plot_widget.addItem(pg.ScatterPlotItem(x=px, y=py, size=4, pen=None, brush=pt_col))

        if show_outliers and len(s['outliers']) > 0:
            ox, oy = (s['outliers'], [pos] * len(s['outliers'])) if horizontal else ([pos] * len(s['outliers']), s['outliers'])
            self.plot_widget.addItem(pg.ScatterPlotItem(x=ox, y=oy, size=5, pen=None, brush=fg))

        if mean_marker:
            mx, my = ([s['mean']], [pos]) if horizontal else ([pos], [s['mean']])
            mcol = pg.mkColor(props.get('color_means', '#d62728'))
            self.plot_widget.addItem(pg.ScatterPlotItem(x=mx, y=my, size=9, symbol='d',
                                                        pen=pg.mkPen(fg, width=1), brush=pg.mkBrush(mcol)))

        offset = half + 0.05
        is_dark = pg.mkColor(pg.getConfigOption('background')).lightness() < 128

        def _readable_label_color(hex_col):
            c = pg.mkColor(hex_col)
            if is_dark and c.lightness() < 80:
                return fg.name()
            if not is_dark and c.lightness() > 210:
                return fg.name()
            return hex_col

        if props.get('show_means', False):
            lx, ly = (s['mean'], pos + offset) if horizontal else (pos + offset, s['mean'])
            self._add_label(f"{s['mean']:.{dec_v}f}", _readable_label_color(props.get('color_means', '#000000')),
                            (0.5, 1) if horizontal else (0, 0.5), lx, ly)
        if props.get('show_q1', False):
            lx, ly = (s['q1'], pos - offset) if horizontal else (pos - offset, s['q1'])
            self._add_label(f"Q1: {s['q1']:.{dec_v}f}", _readable_label_color(props.get('color_q1', '#333333')),
                            (0.5, 0) if horizontal else (1, 0.5), lx, ly)
        if props.get('show_q3', False):
            lx, ly = (s['q3'], pos - offset) if horizontal else (pos - offset, s['q3'])
            self._add_label(f"Q3: {s['q3']:.{dec_v}f}", _readable_label_color(props.get('color_q3', '#333333')),
                            (0.5, 0) if horizontal else (1, 0.5), lx, ly)
        if show_n:
            top_v = float(np.max(data)) if (show_outliers and len(data)) else s['max_val']
            if horizontal:
                self._add_label(f"n={s['n']}", fg.name(), (0, 0.5), top_v, pos)
            else:
                self._add_label(f"n={s['n']}", fg.name(), (0.5, 1), pos, top_v)
        return s

    @staticmethod
    def _sort_keys(keys, groups, y_col, sort_by):
        if sort_by == "median_asc":
            return sorted(keys, key=lambda k: float(np.median(groups[k][y_col].values)))
        if sort_by == "median_desc":
            return sorted(keys, key=lambda k: float(np.median(groups[k][y_col].values)), reverse=True)
        if sort_by == "mean_asc":
            return sorted(keys, key=lambda k: float(np.mean(groups[k][y_col].values)))
        if sort_by == "mean_desc":
            return sorted(keys, key=lambda k: float(np.mean(groups[k][y_col].values)), reverse=True)
        if sort_by == "name":
            return sorted(keys, key=lambda k: str(k))
        return list(keys)

    def _add_label(self, text, color, anchor, x, y):
        item = pg.TextItem(text, color=color, anchor=anchor)
        item.setPos(x, y)
        self.plot_widget.addItem(item)

    def _clear_row_header(self):
        if self.row_header_label is not None:
            try:
                self.plot_widget.getPlotItem().layout.removeItem(self.row_header_label)
            except Exception:
                pass
            self.row_header_label.setParentItem(None)
            self.row_header_label.deleteLater()
            self.row_header_label = None
        # Release fixed sizes possibly set by the X-axis data table
        self.plot_widget.getAxis('left').setMinimumWidth(0)
        self.plot_widget.getAxis('left').setWidth(None)
        self.plot_widget.getAxis('bottom').setHeight(None)

    def _setup_xtable_header(self, x_groups):
        from PyQt6.QtWidgets import QGraphicsTextItem
        header_str = "\n".join([str(c) for c in x_groups])
        self.row_header_label = QGraphicsTextItem()
        color_str = self.plot_widget.getAxis('bottom').pen().color().name()
        self.row_header_label.setHtml(f"<div style='text-align: right; color: {color_str}; line-height: 1.0;'>{header_str.replace(chr(10), '<br>')}</div>")

        axis = self.plot_widget.getAxis('bottom')
        self.row_header_label.setParentItem(axis)
        rect = self.row_header_label.boundingRect()

        tick_offset = axis.style.get('tickTextOffset', 5)
        if isinstance(tick_offset, (list, tuple)):
            tick_offset = tick_offset[1]

        y_offset = max(0, axis.style.get('tickLength', 5)) + tick_offset - 3
        self.row_header_label.setPos(-rect.width() - 5, y_offset)

        left_axis = self.plot_widget.getAxis('left')
        left_axis.setWidth(rect.width() + 30)
        axis.setHeight(rect.height() + y_offset + 15)

    # ------------------------------------------------------------------ box layout builders
    @staticmethod
    def _boxes_xtable(valid_df, y_col, x_groups, props, box_width=0.6):
        """One box per combination of the nested X groups. Returns (boxes, ticks)."""
        boxes, ticks = [], []
        color = pg.mkColor(props.get('color_base', '#1f77b4'))
        for i, (keys, grp) in enumerate(valid_df.groupby(x_groups)):
            if not isinstance(keys, tuple):
                keys = (keys,)
            ticks.append((i, "\n".join(str(k) for k in keys)))
            boxes.append(dict(x=i, data=grp[y_col].values, width=box_width, color=color, name=None, series_key="all"))
        return boxes, ticks

    def _boxes_x_and_hue(self, valid_df, y_col, x_val, hue_val, props, box_width=0.8, sort_by="none"):
        """Boxes dodged by hue inside each X category. Returns (boxes, ticks)."""
        x_series = valid_df[x_val].iloc[:, 0] if isinstance(valid_df[x_val], pd.DataFrame) else valid_df[x_val]
        hue_series = valid_df[hue_val].iloc[:, 0] if isinstance(valid_df[hue_val], pd.DataFrame) else valid_df[hue_val]
        cats_x = list(x_series.dropna().unique())
        if sort_by != "none":
            x_groups_map = dict(list(valid_df.groupby(x_val)))
            cats_x = self._sort_keys(cats_x, x_groups_map, y_col, sort_by)
        cats_hue = ordered(hue_series.dropna().unique(), self.config)

        n_hues = len(cats_hue)
        slot_w = 0.8 / max(1, n_hues)
        actual_w = slot_w * min(0.95, max(0.2, box_width / 0.5 * 0.8))
        boxes, named = [], set()
        for j, hue in enumerate(cats_hue):
            st = get_series(self.config, hue)
            if not st.visible:
                continue
            color = with_alpha(get_cat_color(hue, props, j), st, 200)
            for i, cat_x in enumerate(cats_x):
                data = valid_df[(valid_df[x_val] == cat_x) & (valid_df[hue_val] == hue)][y_col].values
                if len(data) == 0:
                    continue
                name = None
                if hue not in named:  # one legend entry per hue
                    named.add(hue)
                    name = series_label(self.config, hue)
                boxes.append(dict(x=i + (j - n_hues / 2 + 0.5) * slot_w, data=data,
                                  width=actual_w, color=color, name=name, series_key=str(hue)))
        ticks = list(enumerate([str(c) for c in cats_x]))
        return boxes, ticks

    def _boxes_single_group(self, valid_df, y_col, group_col, colored, props, box_width=0.5, sort_by="none"):
        boxes = []
        base = pg.mkColor(props.get('color_base', '#1f77b4'))
        cats = []
        groups = dict(list(valid_df.groupby(group_col)))
        default_idx = {c: i for i, c in enumerate(groups)}
        keys = ordered(groups, self.config) if colored else list(groups)
        if sort_by != "none":
            keys = self._sort_keys(keys, groups, y_col, sort_by)
        for i, cat in enumerate(keys):
            st = get_series(self.config, cat) if colored else None
            cats.append(series_label(self.config, cat) if colored else cat)
            if st is not None and not st.visible:
                continue
            color = with_alpha(get_cat_color(cat, props, default_idx[cat]), st, 200) if colored else base
            boxes.append(dict(x=i, data=groups[cat][y_col].values, width=box_width, color=color, name=None, series_key="all"))
        return boxes, list(enumerate([str(c) for c in cats]))

    def plot_data(self, df, x_col, y_col, hue_col=None, props=None):
        props = self._begin(props)
        try:
            self._render(df, x_col, y_col, hue_col, props)
        finally:
            self._finish()

    def _render(self, df, x_col, y_col, hue_col, props):
        self._clear_row_header()
        self.plot_widget.getAxis('bottom').setTicks(None)
        self.plot_widget.getAxis('left').setTicks(None)
        self.axis_x.is_categorical = False
        self.axis_y.is_categorical = False

        if not y_col or y_col == "None" or y_col not in df.columns: return

        opts = self.config.options or {}
        horizontal = bool(opts.get("horizontal", False))
        box_width = float(opts.get("box_width", 0.5))
        sort_by = opts.get("sort_by", "none")
        dec_v = self.config.x_axis.decimals if horizontal else self.config.y_axis.decimals

        x_val = x_col if x_col and x_col != "None" else None
        hue_val = hue_col if hue_col and hue_col != "None" else None
        show_xtable = props.get('show_xtable', False) and not horizontal
        box_group_cols = props.get('box_group_cols', [])

        x_groups = []
        if show_xtable and box_group_cols:
            x_groups = [c for c in box_group_cols if c in df.columns]
        else:
            if x_val: x_groups.append(x_val)
            if hue_val: x_groups.append(hue_val)

        cols = [y_col] + x_groups
        valid_df = df[cols].dropna()
        if valid_df.empty: return

        valid_df = valid_df.loc[:, ~valid_df.columns.duplicated()].copy()

        self.auto.update(title=tr("plot.box_title", col=y_col))

        use_xtable = bool(show_xtable and x_groups)
        cat_label = '' if use_xtable else (x_val if x_val else '')
        if horizontal:
            self.auto.update(x=y_col, y=cat_label)
        else:
            self.auto.update(x=cat_label, y=y_col)

        if use_xtable:
            boxes, ticks = self._boxes_xtable(valid_df, y_col, x_groups, props, box_width=max(box_width, 0.5))
        else:
            if x_val and hue_val:
                self.plot_widget.addLegend()
                boxes, ticks = self._boxes_x_and_hue(valid_df, y_col, x_val, hue_val, props,
                                                     box_width=box_width, sort_by=sort_by)
            elif x_val or hue_val:
                group_col = x_val if x_val else hue_val
                boxes, ticks = self._boxes_single_group(valid_df, y_col, group_col, bool(hue_val), props,
                                                        box_width=box_width, sort_by=sort_by)
            else:
                boxes = [dict(x=0, data=valid_df[y_col].values, width=box_width,
                              color=pg.mkColor(props.get('color_base', '#1f77b4')), name=None, series_key="all")]
                ticks = [(0, y_col)]

        mean_tracks = {}
        for b in boxes:
            st_box = self._draw_box(b['x'], b['data'], b['width'], b['color'], props, dec_v, b['name'], opts=opts)
            mean_tracks.setdefault(b.get('series_key', 'all'), []).append((b['x'], st_box['mean']))

        if opts.get("connect_means", False):
            mcol = pg.mkColor(props.get('color_means', '#d62728'))
            for pts in mean_tracks.values():
                if len(pts) < 2:
                    continue
                pts.sort(key=lambda t: t[0])
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                if horizontal:
                    xs, ys = ys, xs
                self.plot_widget.addItem(pg.PlotCurveItem(x=xs, y=ys, pen=pg.mkPen(mcol, width=2, style=Qt.PenStyle.DashLine)))

        if horizontal:
            self.axis_y.is_categorical = True
            self.plot_widget.getAxis('left').setTicks([ticks])
            add_limit_lines(self.plot_widget, props, 'vertical')
        else:
            self.plot_widget.getAxis('bottom').setTicks([ticks])
            add_limit_lines(self.plot_widget, props, 'horizontal')

        if use_xtable:
            self._setup_xtable_header(x_groups)


class CorrelationMatrixWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.plot_widget = pg.PlotWidget()
        configure_plot(self.plot_widget)
        self.layout.addWidget(self.plot_widget)

    def plot_data(self, df, selected_cols=None, props=None):
        self.plot_widget.clear()
        if props is None: props = {}
        
        if selected_cols:
            valid_cols = [c for c in selected_cols if c in df.columns]
            df = df[valid_cols]
            
        numeric_df = df.select_dtypes(include=[np.number])
        if numeric_df.empty or numeric_df.shape[1] < 2: return
        
        corr = numeric_df.corr(method='pearson').values
        cols = list(numeric_df.columns)
        
        img = pg.ImageItem(corr)
        try:
            colormap = pg.colormap.get(props.get('palette', 'plasma'), source='matplotlib')
        except:
            colormap = pg.colormap.get('plasma', source='matplotlib')
        img.setColorMap(colormap)
        self.plot_widget.addItem(img)
        
        dec_x = props.get('decimals_x', 2)
        dec_y = props.get('decimals_y', 2)
        mean_val = np.nanmean(corr)
        for i in range(corr.shape[0]):
            for j in range(corr.shape[1]):
                val = corr[i, j]
                color = 'w' if val < mean_val else 'k'
                text = pg.TextItem(f"{val:.{dec_y}f}", color=color, anchor=(0.5, 0.5))
                text.setPos(i + 0.5, j + 0.5)
                self.plot_widget.addItem(text)
        
        self.plot_widget.getAxis('bottom').setTicks([list(enumerate(cols))])
        self.plot_widget.getAxis('left').setTicks([list(enumerate(cols))])
        self.plot_widget.setTitle(props.get('custom_title', 'Correlation Matrix'))

class BarPlotWidget(BasePlotWidget):
    kind = 'bar'

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.axis_x = FormattedAxisItem(orientation='bottom')
        self.axis_y = FormattedAxisItem(orientation='left')
        self.axis_y2 = FormattedAxisItem(orientation='right')
        self.plot_widget = pg.PlotWidget(axisItems={'bottom': self.axis_x, 'left': self.axis_y, 'right': self.axis_y2})
        configure_plot(self.plot_widget)
        self.layout.addWidget(self.plot_widget)

    def plot_data(self, df, x_col, y_col, hue_col=None, props=None):
        props = self._begin(props)
        try:
            self._render(df, x_col, y_col, hue_col, props)
        finally:
            self._finish()

    @staticmethod
    def _aggregate_series(grouped, y_val, agg):
        if not y_val or agg == "count":
            return grouped.size().astype(float)
        fn = getattr(grouped[y_val], agg, None)
        if fn is None:
            return grouped[y_val].mean().astype(float)
        return fn().astype(float)

    @staticmethod
    def _compute_errors(grouped, y_val, vals, err_mode):
        """Returns (lo_err, hi_err) arrays of non-negative half-lengths for each bar."""
        if not y_val or err_mode == "none":
            return None
        if err_mode == "sd":
            sd = grouped[y_val].std().fillna(0.0).to_numpy(dtype=float)
            return sd, sd
        if err_mode == "sem":
            sem = grouped[y_val].sem().fillna(0.0).to_numpy(dtype=float)
            return sem, sem
        if err_mode == "ci95":
            sem = grouped[y_val].sem().fillna(0.0).to_numpy(dtype=float)
            ci = 1.96 * sem
            return ci, ci
        if err_mode == "minmax":
            mn = grouped[y_val].min().to_numpy(dtype=float)
            mx = grouped[y_val].max().to_numpy(dtype=float)
            return np.maximum(0.0, vals - mn), np.maximum(0.0, mx - vals)
        return None

    def _draw_error_bars(self, positions, vals, errs, horizontal, bar_w):
        if errs is None:
            return
        lo_e, hi_e = errs
        fg = fg_color()
        cap = min(0.15, bar_w * 0.25)
        xs, ys = [], []
        for p, v, lo, hi in zip(positions, vals, lo_e, hi_e):
            if not np.isfinite(v) or (lo == 0 and hi == 0):
                continue
            v0, v1 = v - lo, v + hi
            if horizontal:
                xs.extend([v0, v1, v0, v0, v1, v1])
                ys.extend([p, p, p - cap, p + cap, p - cap, p + cap])
            else:
                xs.extend([p, p, p - cap, p + cap, p - cap, p + cap])
                ys.extend([v0, v1, v0, v0, v1, v1])
        if xs:
            self.plot_widget.addItem(pg.PlotCurveItem(x=xs, y=ys, pen=pg.mkPen(fg, width=1.5), connect='pairs'))

    def _draw_value_labels(self, positions, ends, vals, horizontal, dec, is_pct=False):
        fg = fg_color()
        suffix = "%" if is_pct else ""
        for p, end, v in zip(positions, ends, vals):
            if not np.isfinite(v):
                continue
            txt = f"{v:.{dec}f}{suffix}"
            if horizontal:
                item = pg.TextItem(txt, color=fg, anchor=(0, 0.5))
                item.setPos(float(end), float(p))
            else:
                item = pg.TextItem(txt, color=fg, anchor=(0.5, 1))
                item.setPos(float(p), float(end))
            self.plot_widget.addItem(item)

    def _render(self, df, x_col, y_col, hue_col, props):
        self.plot_widget.getAxis('bottom').setTicks(None)
        self.plot_widget.getAxis('left').setTicks(None)
        self.axis_x.is_categorical = False
        self.axis_y.is_categorical = False
        if not x_col or x_col == "None" or x_col not in df.columns: return

        opts = self.config.options or {}
        agg = opts.get("agg", "mean")
        err_mode = opts.get("error_bars", "none")
        bar_mode = opts.get("bar_mode", "grouped")
        sort_by = opts.get("sort_by", "none")
        bar_width = float(opts.get("bar_width", 0.6))
        show_values = bool(opts.get("show_values", False))
        horizontal = bool(opts.get("horizontal", False))
        dec = self.config.x_axis.decimals if horizontal else self.config.y_axis.decimals

        cols = [x_col]
        hue_val = hue_col if hue_col and hue_col != "None" else None
        y_val = y_col if y_col and y_col != "None" else None
        if hue_val and hue_val in df.columns: cols.append(hue_val)
        if y_val and y_val in df.columns: cols.append(y_val)

        valid_df = df[cols].dropna()
        if valid_df.empty: return

        val_label = f"{agg}({y_val})" if (y_val and agg != "mean") else (y_val if y_val else tr("plot.count"))
        if hue_val and bar_mode == "stacked_100":
            val_label = tr("plot.percent")
        if horizontal:
            self.auto.update(title=tr("plot.bar_title"), x=val_label, y=x_col)
        else:
            self.auto.update(title=tr("plot.bar_title"), x=x_col, y=val_label)

        if hue_val:
            self.plot_widget.addLegend()
            grp = valid_df.groupby([x_col, hue_val])
            counts = self._aggregate_series(grp, y_val, agg).unstack(fill_value=0.0)
            if sort_by == "value_desc":
                counts = counts.loc[counts.sum(axis=1).sort_values(ascending=False).index]
            elif sort_by == "value_asc":
                counts = counts.loc[counts.sum(axis=1).sort_values(ascending=True).index]
            elif sort_by == "name":
                counts = counts.loc[sorted(counts.index, key=str)]

            cats = list(counts.index)
            cats_str = [str(c) for c in cats]
            ticks = [list(enumerate(cats_str))]

            hues = ordered(counts.columns, self.config)
            visible_hues = [h for h in hues if get_series(self.config, h).visible]
            default_idx = {c: i for i, c in enumerate(counts.columns)}

            if bar_mode in ("stacked", "stacked_100"):
                totals = counts[visible_hues].sum(axis=1).replace(0, np.nan) if (bar_mode == "stacked_100" and visible_hues) else None
                base_arr = np.zeros(len(cats), dtype=float)
                xs = np.arange(len(cats), dtype=float)
                for hue in visible_hues:
                    st = get_series(self.config, hue)
                    vals = counts[hue].fillna(0.0).to_numpy(dtype=float)
                    if totals is not None:
                        vals = np.nan_to_num(vals / totals.to_numpy(dtype=float) * 100.0, nan=0.0)
                    color = with_alpha(get_cat_color(hue, props, default_idx[hue]), st, 200)
                    if horizontal:
                        bg = pg.BarGraphItem(y=xs, x0=base_arr.copy(), x1=base_arr + vals, height=bar_width,
                                             brush=color, name=series_label(self.config, hue))
                    else:
                        bg = pg.BarGraphItem(x=xs, y0=base_arr.copy(), y1=base_arr + vals, width=bar_width,
                                             brush=color, name=series_label(self.config, hue))
                    self.plot_widget.addItem(bg)
                    if show_values:
                        self._draw_value_labels(xs, base_arr + vals * 0.5, vals, horizontal, dec, is_pct=(bar_mode == "stacked_100"))
                    base_arr = base_arr + vals
            else:
                n_hues = max(1, len(hues))
                width = min(0.9, bar_width + 0.2) / n_hues
                for pos, hue in enumerate(hues):
                    st = get_series(self.config, hue)
                    if not st.visible:
                        continue
                    x_pos = np.arange(len(cats), dtype=float) + (pos - n_hues / 2.0 + 0.5) * width
                    vals = counts[hue].fillna(0.0).to_numpy(dtype=float)
                    color = with_alpha(get_cat_color(hue, props, default_idx[hue]), st, 200)
                    if horizontal:
                        bg = pg.BarGraphItem(y=x_pos, x0=np.zeros_like(vals), x1=vals, height=width,
                                             brush=color, name=series_label(self.config, hue))
                    else:
                        bg = pg.BarGraphItem(x=x_pos, height=vals, width=width,
                                             brush=color, name=series_label(self.config, hue))
                    self.plot_widget.addItem(bg)
                    if err_mode != "none" and y_val:
                        sub_g = valid_df[valid_df[hue_val] == hue].groupby(x_col)
                        lo_list, hi_list = [], []
                        for c_cat, v_cat in zip(cats, vals):
                            if c_cat in sub_g.groups:
                                s_vals = sub_g.get_group(c_cat)[y_val].to_numpy(dtype=float)
                                if err_mode == "sd":
                                    e = float(np.std(s_vals, ddof=1)) if len(s_vals) > 1 else 0.0
                                    lo_list.append(e); hi_list.append(e)
                                elif err_mode == "sem":
                                    e = float(np.std(s_vals, ddof=1) / np.sqrt(len(s_vals))) if len(s_vals) > 1 else 0.0
                                    lo_list.append(e); hi_list.append(e)
                                elif err_mode == "ci95":
                                    e = float(1.96 * np.std(s_vals, ddof=1) / np.sqrt(len(s_vals))) if len(s_vals) > 1 else 0.0
                                    lo_list.append(e); hi_list.append(e)
                                elif err_mode == "minmax":
                                    lo_list.append(max(0.0, v_cat - float(np.min(s_vals))))
                                    hi_list.append(max(0.0, float(np.max(s_vals)) - v_cat))
                            else:
                                lo_list.append(0.0); hi_list.append(0.0)
                        self._draw_error_bars(x_pos, vals, (np.array(lo_list), np.array(hi_list)), horizontal, width)
                    if show_values:
                        self._draw_value_labels(x_pos, vals, vals, horizontal, dec)
        else:
            if y_val:
                grp = valid_df.groupby(x_col, sort=False)
                counts = self._aggregate_series(grp, y_val, agg)
            else:
                counts = valid_df[x_col].value_counts().astype(float)
                grp = None

            if sort_by == "value_desc":
                counts = counts.sort_values(ascending=False)
            elif sort_by == "value_asc":
                counts = counts.sort_values(ascending=True)
            elif sort_by == "name":
                counts = counts.loc[sorted(counts.index, key=str)]

            cats = list(counts.index)
            cats_str = [str(c) for c in cats]
            ticks = [list(enumerate(cats_str))]
            xs = np.arange(len(cats), dtype=float)
            vals = counts.to_numpy(dtype=float)
            brush = pg.mkColor(props.get('color_base', '#1f77b4'))
            if horizontal:
                bg = pg.BarGraphItem(y=xs, x0=np.zeros_like(vals), x1=vals, height=bar_width, brush=brush)
            else:
                bg = pg.BarGraphItem(x=xs, height=vals, width=bar_width, brush=brush)
            self.plot_widget.addItem(bg)
            if grp is not None and err_mode != "none":
                # align error bars to the sorted category order
                g_re = valid_df.groupby(x_col)
                lo_e, hi_e = [], []
                for c_cat, v_cat in zip(cats, vals):
                    s_vals = g_re.get_group(c_cat)[y_val].to_numpy(dtype=float)
                    if err_mode == "sd":
                        e = float(np.std(s_vals, ddof=1)) if len(s_vals) > 1 else 0.0
                        lo_e.append(e); hi_e.append(e)
                    elif err_mode == "sem":
                        e = float(np.std(s_vals, ddof=1) / np.sqrt(len(s_vals))) if len(s_vals) > 1 else 0.0
                        lo_e.append(e); hi_e.append(e)
                    elif err_mode == "ci95":
                        e = float(1.96 * np.std(s_vals, ddof=1) / np.sqrt(len(s_vals))) if len(s_vals) > 1 else 0.0
                        lo_e.append(e); hi_e.append(e)
                    elif err_mode == "minmax":
                        lo_e.append(max(0.0, v_cat - float(np.min(s_vals))))
                        hi_e.append(max(0.0, float(np.max(s_vals)) - v_cat))
                self._draw_error_bars(xs, vals, (np.array(lo_e), np.array(hi_e)), horizontal, bar_width)
            if show_values:
                self._draw_value_labels(xs, vals, vals, horizontal, dec)

        if horizontal:
            self.axis_y.is_categorical = True
            self.plot_widget.getAxis('left').setTicks(ticks)
            add_limit_lines(self.plot_widget, props, 'vertical')
        else:
            self.plot_widget.getAxis('bottom').setTicks(ticks)
            add_limit_lines(self.plot_widget, props, 'horizontal')

class LinePlotWidget(BasePlotWidget):
    kind = 'line'
    log_axes = ('x', 'y')

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.axis_x = FormattedAxisItem(orientation='bottom')
        self.axis_y = FormattedAxisItem(orientation='left')
        self.axis_y2 = FormattedAxisItem(orientation='right')
        self.plot_widget = pg.PlotWidget(axisItems={'bottom': self.axis_x, 'left': self.axis_y, 'right': self.axis_y2})
        configure_plot(self.plot_widget)
        self.layout.addWidget(self.plot_widget)

    def plot_data(self, df, x_col, y_col, hue_col=None, props=None):
        props = self._begin(props)
        try:
            self._render(df, x_col, y_col, hue_col, props)
        finally:
            self._finish()

    def _render(self, df, x_col, y_col, hue_col, props):
        if not x_col or x_col == "None" or x_col not in df.columns: return
        if not y_col or y_col == "None" or y_col not in df.columns: return
        
        cols = [x_col, y_col]
        hue_val = hue_col if hue_col and hue_col != "None" else None
        if hue_val and hue_val in df.columns: cols.append(hue_val)
            
        self.plot_widget.getAxis('bottom').setTicks(None)
        valid_df = df[cols].dropna().sort_values(by=x_col)
        if valid_df.empty: return
        
        is_date = pd.api.types.is_datetime64_any_dtype(valid_df[x_col])
        if not pd.api.types.is_numeric_dtype(valid_df[x_col]) and not is_date:
            try:
                valid_df[x_col] = pd.to_datetime(valid_df[x_col])
                is_date = True
            except: pass
            
        self.axis_x.is_date = is_date
        
        # Categorical X: plot at integer positions and label the ticks with the categories
        is_cat = not is_date and not pd.api.types.is_numeric_dtype(valid_df[x_col])
        cat_map = {}
        if is_cat:
            cat_map = {c: i for i, c in enumerate(pd.unique(valid_df[x_col]))}
            self.plot_widget.getAxis('bottom').setTicks([[(i, str(c)) for c, i in cat_map.items()]])
            
        def to_x(series):
            if is_date:
                return series.astype('int64').to_numpy() // 10**9 # seconds for pyqtgraph
            if is_cat:
                return series.map(cat_map).to_numpy(dtype=float)
            return series.to_numpy()
            
        x_data = to_x(valid_df[x_col])
            
        opts = self.config.options or {}
        agg = opts.get("agg", "none")
        band = opts.get("band", "none")
        line_mode = opts.get("line_mode", "line")
        rolling = int(opts.get("rolling", 0))
        base_ls = opts.get("line_style", "solid")
        base_lw = float(opts.get("line_width", 2.0))
        base_marker = opts.get("marker", "o")
        highlight_extrema = bool(opts.get("highlight_extrema", False))
        dec_y = self.config.y_axis.decimals

        from plots.style.series import LINE_STYLES

        def _prep_series(sub_df):
            if agg == "none":
                return to_x(sub_df[x_col]), sub_df[y_col].to_numpy(dtype=float), None, None
            g = sub_df.groupby(x_col, sort=True)[y_col]
            agg_s = getattr(g, agg)()
            xs = to_x(pd.Series(agg_s.index))
            ys = agg_s.to_numpy(dtype=float)
            lo_b, hi_b = None, None
            if band == "sd":
                sd = g.std().fillna(0.0).to_numpy(dtype=float)
                lo_b, hi_b = ys - sd, ys + sd
            elif band == "ci95":
                ci = 1.96 * g.sem().fillna(0.0).to_numpy(dtype=float)
                lo_b, hi_b = ys - ci, ys + ci
            elif band == "minmax":
                lo_b, hi_b = g.min().to_numpy(dtype=float), g.max().to_numpy(dtype=float)
            return xs, ys, lo_b, hi_b

        def _to_step(xs, ys):
            if len(xs) < 2:
                return xs, ys
            sx = np.empty(len(xs) * 2 - 1, dtype=float)
            sy = np.empty(len(ys) * 2 - 1, dtype=float)
            sx[0::2] = xs
            sx[1::2] = xs[1:]
            sy[0::2] = ys
            sy[1::2] = ys[:-1]
            return sx, sy

        def _draw_line_series(xs, ys, lo_b, hi_b, color, pen, sym, sym_size, label_name):
            if lo_b is not None and hi_b is not None and len(xs) >= 2:
                fill_col = pg.mkColor(color); fill_col.setAlpha(55)
                c_lo = pg.PlotCurveItem(x=xs, y=lo_b, pen=pg.mkPen(None))
                c_hi = pg.PlotCurveItem(x=xs, y=hi_b, pen=pg.mkPen(None))
                self.plot_widget.addItem(pg.FillBetweenItem(c_lo, c_hi, brush=pg.mkBrush(fill_col)))

            px, py = _to_step(xs, ys) if line_mode == "step" else (xs, ys)
            kw = {}
            if sym and line_mode != "step":
                kw = dict(symbol=sym, symbolBrush=pg.mkBrush(color), symbolPen=pg.mkPen(color), symbolSize=sym_size)
            if line_mode == "area":
                area_col = pg.mkColor(color); area_col.setAlpha(60)
                kw["fillLevel"] = 0
                kw["brush"] = pg.mkBrush(area_col)
            self.plot_widget.plot(px, py, pen=pen, name=label_name, **kw)

            if rolling > 1 and len(ys) >= rolling:
                ma = pd.Series(ys).rolling(rolling, min_periods=1).mean().to_numpy(dtype=float)
                ma_col = pg.mkColor(color); ma_col.setAlpha(255)
                self.plot_widget.addItem(pg.PlotCurveItem(
                    x=xs, y=ma, pen=pg.mkPen(ma_col, width=max(2.5, base_lw + 0.5), style=Qt.PenStyle.DashLine)))

            if highlight_extrema and len(ys) > 0:
                fg = fg_color()
                i_max, i_min = int(np.argmax(ys)), int(np.argmin(ys))
                for idx_e, tag, col_e, anc in ((i_max, "Max", "#2ca02c", (0.5, 1)),
                                               (i_min, "Min", "#d62728", (0.5, 0))):
                    self.plot_widget.addItem(pg.ScatterPlotItem(
                        x=[float(xs[idx_e])], y=[float(ys[idx_e])], size=10, symbol='star',
                        pen=pg.mkPen(fg), brush=pg.mkBrush(col_e)))
                    t = pg.TextItem(f"{tag}: {ys[idx_e]:.{dec_y}f}", color=fg, anchor=anc)
                    t.setPos(float(xs[idx_e]), float(ys[idx_e]))
                    self.plot_widget.addItem(t)

        self.auto.update(title=tr("plot.line_title", y=y_col, x=x_col), x=x_col, y=y_col)
        
        y2_col = props.get('y2_col')
        has_y2 = bool(y2_col and y2_col != "None" and y2_col in df.columns)

        if hue_val:
            self.plot_widget.addLegend()
            groups = dict(list(valid_df.groupby(hue_val)))
            default_idx = {c: i for i, c in enumerate(groups)}
            for name in ordered(groups, self.config):
                st = get_series(self.config, name)
                if not st.visible:
                    continue
                gx, gy, lo_b, hi_b = _prep_series(groups[name])
                color = with_alpha(get_cat_color(name, props, default_idx[name]), st, 200)
                pen = pg.mkPen(color, width=st.line_width or base_lw, style=qt_line_style(st))
                sym = marker_symbol(st, default=base_marker)
                _draw_line_series(gx, gy, lo_b, hi_b, color, pen, sym, st.marker_size or 7,
                                  series_label(self.config, name))
        else:
            if has_y2:
                self.plot_widget.addLegend()
            gx, gy, lo_b, hi_b = _prep_series(valid_df)
            color = pg.mkColor(props.get('color_base', '#1f77b4'))
            pen = pg.mkPen(color, width=base_lw, style=LINE_STYLES.get(base_ls, Qt.PenStyle.SolidLine))
            sym = None if base_marker == "none" else base_marker
            _draw_line_series(gx, gy, lo_b, hi_b, color, pen, sym, 7, y_col if has_y2 else None)

        if has_y2:
            sub = df[[x_col, y2_col]].dropna().sort_values(by=x_col)
            if not sub.empty:
                if is_date and not pd.api.types.is_datetime64_any_dtype(sub[x_col]):
                    try:
                        sub = sub.copy()
                        sub[x_col] = pd.to_datetime(sub[x_col])
                    except Exception:
                        pass
                x2 = to_x(sub[x_col])
                y2 = sub[y2_col].to_numpy(dtype=float)
                if self.is_log('x'):
                    mask = x2 > 0
                    x2 = np.log10(x2[mask])
                    y2 = y2[mask]
                if len(x2):
                    st = self.config.y2_style
                    color = with_alpha(pg.mkColor(self.config.y2_color), st, 220)
                    pen = pg.mkPen(color, width=st.line_width or 2, style=qt_line_style(st))
                    sym = marker_symbol(st)
                    kw = dict(symbol=sym, symbolBrush=pg.mkBrush(color), symbolPen=pg.mkPen(color),
                              symbolSize=st.marker_size or 7) if sym else {}
                    self.add_y2_plot(x2, y2, name=st.label or f"{y2_col} (Y2)", pen=pen, **kw)
                    self.auto['y2'] = y2_col

        add_limit_lines(self.plot_widget, props, 'horizontal', log=self.is_log('y'))
