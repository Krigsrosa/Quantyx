"""Plot-specific options editor (one stacked page per standard plot type)."""
from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QStackedWidget, QFormLayout, QComboBox,
                             QSpinBox, QDoubleSpinBox, QCheckBox, QLineEdit)

from plots.style import MARKERS, GRID_STYLES
from plots.stats_overlays import TRENDLINE_TYPES
from utils.i18n import tr, combo_value, set_combo_by_value

SCATTER_MARKERS = [m for m in MARKERS if m != "none"]
WHISKER_MODES = ("1.5*IQR", "min-max", "p5-p95", "p10-p90")
BOX_SORTS = ("none", "median_asc", "median_desc", "mean_asc", "mean_desc", "name")
BAR_AGGS = ("mean", "median", "sum", "count", "min", "max", "std")
BAR_ERRORS = ("none", "sd", "sem", "ci95", "minmax")
BAR_MODES = ("grouped", "stacked", "stacked_100")
BAR_SORTS = ("none", "value_desc", "value_asc", "name")
HIST_METHODS = ("auto", "sturges", "fd", "scott", "fixed")
HIST_NORMS = ("count", "percent", "density", "cumulative")
HIST_FITS = ("none", "normal", "kde")
HIST_MODES = ("overlay", "stacked", "dodged")
LINE_AGGS = ("none", "mean", "median", "sum")
LINE_BANDS = ("none", "sd", "minmax", "ci95")
LINE_MODES = ("line", "step", "area")
PIE_AGGS = ("sum", "mean", "median", "count")
PIE_SORTS = ("value_desc", "value_asc", "name")
PIE_LABELS = ("percent", "value", "name_percent", "none")
RADAR_AGGS = ("mean", "median", "min", "max", "sum")
RADAR_NORMS = ("minmax", "max", "raw")

OPTION_DEFAULTS = {
    "scatter": {"size_col": "None", "size_min": 4, "size_max": 24, "marker": "o", "alpha": 0.85,
                "edge": False, "jitter_x": 0.0, "jitter_y": 0.0, "label_col": "None",
                "trendline": "none", "trend_per_group": False, "trend_ci": False, "conf_ellipse": False},
    "box": {"whisker_mode": "1.5*IQR", "box_width": 0.5, "mean_marker": False, "connect_means": False,
            "show_points": False, "show_outliers": True, "show_n": False, "horizontal": False, "sort_by": "none"},
    "bar": {"agg": "mean", "error_bars": "none", "bar_mode": "grouped", "sort_by": "none",
            "bar_width": 0.6, "show_values": False, "horizontal": False},
    "hist": {"bin_method": "auto", "bins": 20, "norm": "count", "fit": "none", "hist_mode": "overlay",
             "bar_alpha": 0.70, "bar_edge": True, "show_capability": True, "lsl": "", "target": "", "usl": "", "shade_spec": False},
    "line": {"agg": "none", "band": "none", "line_mode": "line", "rolling": 0, "line_style": "solid",
             "line_width": 2.0, "marker": "o", "highlight_extrema": False},
    "pie": {"agg": "sum", "hole_ratio": 0.0, "top_n": 8, "sort_by": "value_desc",
            "start_angle": 90, "label_mode": "percent", "explode_top": False},
    "radar": {"agg": "mean", "norm": "minmax", "fill_alpha": 0.25, "line_width": 2.2,
              "grid_rings": 5, "show_markers": True, "show_values": False},
}


class PlotOptionsEditor(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._kind = "scatter"
        self._building = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self._pages = {
            "scatter": self._build_scatter(),
            "box": self._build_box(),
            "bar": self._build_bar(),
            "hist": self._build_hist(),
            "line": self._build_line(),
            "pie": self._build_pie(),
            "radar": self._build_radar(),
        }
        for page in self._pages.values():
            self.stack.addWidget(page)
        self.set_kind("scatter")
        self.retranslate_ui()

    def retranslate_ui(self):
        def _lbl(page_key, field, tr_key):
            lbl = self._pages[page_key].layout().labelForField(field)
            if lbl is not None:
                lbl.setText(tr(tr_key))

        # Scatter
        _lbl("scatter", self.sc_point_size, "opts.sc.point_size")
        _lbl("scatter", self.sc_size_col, "opts.sc.size_by")
        _lbl("scatter", self.sc_size_min, "opts.sc.size_min")
        _lbl("scatter", self.sc_size_max, "opts.sc.size_max")
        _lbl("scatter", self.sc_marker, "opts.sc.marker")
        _lbl("scatter", self.sc_alpha, "opts.sc.opacity")
        self.sc_edge.setText(tr("opts.sc.edge"))
        _lbl("scatter", self.sc_jitter_x, "opts.sc.jitter_x")
        _lbl("scatter", self.sc_jitter_y, "opts.sc.jitter_y")
        _lbl("scatter", self.sc_label_col, "opts.sc.labels")
        _lbl("scatter", self.sc_trend, "opts.sc.trendline")
        self.sc_trend_group.setText(tr("opts.sc.trend_group"))
        self.sc_trend_ci.setText(tr("opts.sc.trend_ci"))
        self.sc_ellipse.setText(tr("opts.sc.ellipse"))
        for cmb in (self.sc_size_col, self.sc_label_col):
            if cmb.count() > 0 and (cmb.itemData(0) == "None" or cmb.itemText(0) == "None"):
                cmb.setItemData(0, "None")
                cmb.setItemText(0, tr("common.none"))

        # Boxplot
        _lbl("box", self.bx_whisker, "opts.bx.whiskers")
        _lbl("box", self.bx_width, "opts.bx.width")
        _lbl("box", self.bx_sort, "opts.bx.sort")
        self.bx_mean_marker.setText(tr("opts.bx.mean_marker"))
        self.bx_connect_means.setText(tr("opts.bx.connect_means"))
        self.bx_points.setText(tr("opts.bx.points"))
        self.bx_outliers.setText(tr("opts.bx.outliers"))
        self.bx_show_n.setText(tr("opts.bx.show_n"))
        self.bx_horizontal.setText(tr("opts.bx.horizontal"))

        # Bar
        _lbl("bar", self.br_agg, "opts.br.agg")
        _lbl("bar", self.br_err, "opts.br.err")
        _lbl("bar", self.br_mode, "opts.br.mode")
        _lbl("bar", self.br_sort, "opts.br.sort")
        _lbl("bar", self.br_width, "opts.br.width")
        self.br_values.setText(tr("opts.br.values"))
        self.br_horizontal.setText(tr("opts.br.horizontal"))

        # Histogram
        _lbl("hist", self.hs_method, "opts.hs.method")
        _lbl("hist", self.hs_bins, "opts.hs.bins")
        _lbl("hist", self.hs_norm, "opts.hs.norm")
        _lbl("hist", self.hs_fit, "opts.hs.fit")
        _lbl("hist", self.hs_mode, "opts.hs.mode")
        _lbl("hist", self.hs_alpha, "opts.hs.opacity")
        self.hs_edge.setText(tr("opts.hs.edge"))
        self.hs_cap.setText(tr("opts.hs.cap"))
        _lbl("hist", self.hs_lsl, "opts.hs.lsl")
        self.hs_lsl.setPlaceholderText(tr("opts.hs.lsl_ph"))
        _lbl("hist", self.hs_target, "opts.hs.target")
        self.hs_target.setPlaceholderText(tr("opts.hs.target_ph"))
        _lbl("hist", self.hs_usl, "opts.hs.usl")
        self.hs_usl.setPlaceholderText(tr("opts.hs.usl_ph"))
        self.hs_shade.setText(tr("opts.hs.shade"))

        # Line
        _lbl("line", self.ln_agg, "opts.ln.agg")
        _lbl("line", self.ln_band, "opts.ln.band")
        _lbl("line", self.ln_mode, "opts.ln.mode")
        _lbl("line", self.ln_rolling, "opts.ln.rolling")
        self.ln_rolling.setSpecialValueText(tr("common.off"))
        _lbl("line", self.ln_style, "opts.ln.style")
        _lbl("line", self.ln_width, "opts.ln.width")
        _lbl("line", self.ln_marker, "opts.ln.marker")
        self.ln_extrema.setText(tr("opts.ln.extrema"))

        # Pie / Donut
        _lbl("pie", self.pi_agg, "opts.pi.agg")
        _lbl("pie", self.pi_hole, "opts.pi.hole")
        _lbl("pie", self.pi_top_n, "opts.pi.top_n")
        _lbl("pie", self.pi_sort, "opts.pi.sort")
        _lbl("pie", self.pi_start, "opts.pi.start")
        _lbl("pie", self.pi_labels, "opts.pi.labels")
        self.pi_explode.setText(tr("opts.pi.explode"))

        # Radar
        _lbl("radar", self.rd_agg, "opts.rd.agg")
        _lbl("radar", self.rd_norm, "opts.rd.norm")
        _lbl("radar", self.rd_alpha, "opts.rd.alpha")
        _lbl("radar", self.rd_width, "opts.rd.width")
        _lbl("radar", self.rd_rings, "opts.rd.rings")
        self.rd_markers.setText(tr("opts.rd.markers"))
        self.rd_values.setText(tr("opts.rd.values"))

    def _emit(self, *_):
        if not self._building:
            self.changed.emit()

    # ------------------------------------------------------------------ pages
    def _build_scatter(self):
        w = QWidget()
        f = QFormLayout(w); f.setContentsMargins(0, 0, 0, 0)

        self.sc_point_size = QSpinBox(); self.sc_point_size.setRange(1, 50); self.sc_point_size.setValue(5)
        self.sc_point_size.setToolTip("Marker diameter in pixels for Scatter plots (1 to 50).")
        self.sc_size_col = QComboBox(); self.sc_size_col.addItem("None")
        self.sc_size_min = QSpinBox(); self.sc_size_min.setRange(2, 50); self.sc_size_min.setValue(4)
        self.sc_size_max = QSpinBox(); self.sc_size_max.setRange(4, 80); self.sc_size_max.setValue(24)
        self.sc_marker = QComboBox(); self.sc_marker.addItems(SCATTER_MARKERS)
        self.sc_alpha = QSpinBox(); self.sc_alpha.setRange(5, 100); self.sc_alpha.setValue(85); self.sc_alpha.setSuffix(" %")
        self.sc_edge = QCheckBox("Marker outline")
        self.sc_jitter_x = QDoubleSpinBox(); self.sc_jitter_x.setRange(0.0, 0.5); self.sc_jitter_x.setSingleStep(0.02); self.sc_jitter_x.setDecimals(2)
        self.sc_jitter_y = QDoubleSpinBox(); self.sc_jitter_y.setRange(0.0, 0.5); self.sc_jitter_y.setSingleStep(0.02); self.sc_jitter_y.setDecimals(2)
        self.sc_label_col = QComboBox(); self.sc_label_col.addItem("None")
        self.sc_trend = QComboBox(); self.sc_trend.addItems(TRENDLINE_TYPES)
        self.sc_trend_group = QCheckBox("Trendline per group")
        self.sc_trend_ci = QCheckBox("95% confidence band")
        self.sc_ellipse = QCheckBox("95% confidence ellipse")

        for c in (self.sc_size_col, self.sc_marker, self.sc_label_col, self.sc_trend):
            c.currentIndexChanged.connect(self._emit)
        for s in (self.sc_point_size, self.sc_size_min, self.sc_size_max, self.sc_alpha, self.sc_jitter_x, self.sc_jitter_y):
            s.valueChanged.connect(self._emit)
        for chk in (self.sc_edge, self.sc_trend_group, self.sc_trend_ci, self.sc_ellipse):
            chk.toggled.connect(self._emit)

        f.addRow("Point size:", self.sc_point_size)
        f.addRow("Size by (bubble):", self.sc_size_col)
        f.addRow("Bubble min px:", self.sc_size_min)
        f.addRow("Bubble max px:", self.sc_size_max)
        f.addRow("Marker:", self.sc_marker)
        f.addRow("Opacity:", self.sc_alpha)
        f.addRow("", self.sc_edge)
        f.addRow("Jitter X:", self.sc_jitter_x)
        f.addRow("Jitter Y:", self.sc_jitter_y)
        f.addRow("Point labels:", self.sc_label_col)
        f.addRow("Trendline:", self.sc_trend)
        f.addRow("", self.sc_trend_group)
        f.addRow("", self.sc_trend_ci)
        f.addRow("", self.sc_ellipse)
        return w

    def _build_box(self):
        w = QWidget()
        f = QFormLayout(w); f.setContentsMargins(0, 0, 0, 0)

        self.bx_whisker = QComboBox(); self.bx_whisker.addItems(WHISKER_MODES)
        self.bx_width = QDoubleSpinBox(); self.bx_width.setRange(0.1, 0.95); self.bx_width.setSingleStep(0.05); self.bx_width.setValue(0.5)
        self.bx_mean_marker = QCheckBox("Mean marker (◆)")
        self.bx_connect_means = QCheckBox("Connect means")
        self.bx_points = QCheckBox("Overlay points (jitter)")
        self.bx_outliers = QCheckBox("Show outliers"); self.bx_outliers.setChecked(True)
        self.bx_show_n = QCheckBox("Show group count (n)")
        self.bx_horizontal = QCheckBox("Horizontal")
        self.bx_sort = QComboBox(); self.bx_sort.addItems(BOX_SORTS)

        for c in (self.bx_whisker, self.bx_sort):
            c.currentIndexChanged.connect(self._emit)
        self.bx_width.valueChanged.connect(self._emit)
        for chk in (self.bx_mean_marker, self.bx_connect_means, self.bx_points,
                    self.bx_outliers, self.bx_show_n, self.bx_horizontal):
            chk.toggled.connect(self._emit)

        f.addRow("Whiskers:", self.bx_whisker)
        f.addRow("Box width:", self.bx_width)
        f.addRow("Sort groups:", self.bx_sort)
        f.addRow("", self.bx_mean_marker)
        f.addRow("", self.bx_connect_means)
        f.addRow("", self.bx_points)
        f.addRow("", self.bx_outliers)
        f.addRow("", self.bx_show_n)
        f.addRow("", self.bx_horizontal)
        return w

    def _build_bar(self):
        w = QWidget()
        f = QFormLayout(w); f.setContentsMargins(0, 0, 0, 0)

        self.br_agg = QComboBox(); self.br_agg.addItems(BAR_AGGS)
        self.br_err = QComboBox(); self.br_err.addItems(BAR_ERRORS)
        self.br_mode = QComboBox(); self.br_mode.addItems(BAR_MODES)
        self.br_sort = QComboBox(); self.br_sort.addItems(BAR_SORTS)
        self.br_width = QDoubleSpinBox(); self.br_width.setRange(0.1, 0.95); self.br_width.setSingleStep(0.05); self.br_width.setValue(0.6)
        self.br_values = QCheckBox("Show value labels")
        self.br_horizontal = QCheckBox("Horizontal")

        for c in (self.br_agg, self.br_err, self.br_mode, self.br_sort):
            c.currentIndexChanged.connect(self._emit)
        self.br_width.valueChanged.connect(self._emit)
        for chk in (self.br_values, self.br_horizontal):
            chk.toggled.connect(self._emit)

        f.addRow("Aggregation:", self.br_agg)
        f.addRow("Error bars:", self.br_err)
        f.addRow("Layout:", self.br_mode)
        f.addRow("Sort:", self.br_sort)
        f.addRow("Bar width:", self.br_width)
        f.addRow("", self.br_values)
        f.addRow("", self.br_horizontal)
        return w

    def _build_hist(self):
        w = QWidget()
        f = QFormLayout(w); f.setContentsMargins(0, 0, 0, 0)

        self.hs_method = QComboBox(); self.hs_method.addItems(HIST_METHODS)
        self.hs_bins = QSpinBox(); self.hs_bins.setRange(2, 500); self.hs_bins.setValue(20); self.hs_bins.setEnabled(False)
        self.hs_norm = QComboBox(); self.hs_norm.addItems(HIST_NORMS)
        self.hs_fit = QComboBox(); self.hs_fit.addItems(HIST_FITS)
        self.hs_mode = QComboBox(); self.hs_mode.addItems(HIST_MODES)
        self.hs_alpha = QSpinBox(); self.hs_alpha.setRange(10, 100); self.hs_alpha.setValue(70); self.hs_alpha.setSuffix(" %")
        self.hs_edge = QCheckBox("Bar outline"); self.hs_edge.setChecked(True)
        self.hs_cap = QCheckBox("Show Cp/Cpk (when LSL/USL set)"); self.hs_cap.setChecked(True)
        self.hs_lsl = QLineEdit(); self.hs_lsl.setPlaceholderText("Lower Spec Limit (LSL)")
        self.hs_target = QLineEdit(); self.hs_target.setPlaceholderText("Optional Target (for Cpm)")
        self.hs_usl = QLineEdit(); self.hs_usl.setPlaceholderText("Upper Spec Limit (USL)")
        self.hs_shade = QCheckBox("Shade spec region (LSL–USL)")

        self.hs_method.currentTextChanged.connect(lambda txt: self.hs_bins.setEnabled(txt == "fixed"))
        for c in (self.hs_method, self.hs_norm, self.hs_fit, self.hs_mode):
            c.currentIndexChanged.connect(self._emit)
        for s in (self.hs_bins, self.hs_alpha):
            s.valueChanged.connect(self._emit)
        for chk in (self.hs_edge, self.hs_cap, self.hs_shade):
            chk.toggled.connect(self._emit)
        for e in (self.hs_lsl, self.hs_target, self.hs_usl):
            e.editingFinished.connect(self._emit)

        f.addRow("Binning:", self.hs_method)
        f.addRow("Bins (fixed):", self.hs_bins)
        f.addRow("Y scale:", self.hs_norm)
        f.addRow("Curve fit:", self.hs_fit)
        f.addRow("Hue layout:", self.hs_mode)
        f.addRow("Opacity:", self.hs_alpha)
        f.addRow("", self.hs_edge)
        f.addRow("", self.hs_cap)
        f.addRow("LSL:", self.hs_lsl)
        f.addRow("Target:", self.hs_target)
        f.addRow("USL:", self.hs_usl)
        f.addRow("", self.hs_shade)
        return w

    def _build_line(self):
        w = QWidget()
        f = QFormLayout(w); f.setContentsMargins(0, 0, 0, 0)

        self.ln_agg = QComboBox(); self.ln_agg.addItems(LINE_AGGS)
        self.ln_band = QComboBox(); self.ln_band.addItems(LINE_BANDS)
        self.ln_mode = QComboBox(); self.ln_mode.addItems(LINE_MODES)
        self.ln_rolling = QSpinBox(); self.ln_rolling.setRange(0, 200); self.ln_rolling.setSpecialValueText("Off")
        self.ln_style = QComboBox(); self.ln_style.addItems(GRID_STYLES)
        self.ln_width = QDoubleSpinBox(); self.ln_width.setRange(0.5, 10.0); self.ln_width.setSingleStep(0.5); self.ln_width.setValue(2.0)
        self.ln_marker = QComboBox(); self.ln_marker.addItems(MARKERS)
        self.ln_extrema = QCheckBox("Highlight min/max")

        for c in (self.ln_agg, self.ln_band, self.ln_mode, self.ln_style, self.ln_marker):
            c.currentIndexChanged.connect(self._emit)
        for s in (self.ln_rolling, self.ln_width):
            s.valueChanged.connect(self._emit)
        self.ln_extrema.toggled.connect(self._emit)

        f.addRow("Aggregate X:", self.ln_agg)
        f.addRow("Spread band:", self.ln_band)
        f.addRow("Mode:", self.ln_mode)
        f.addRow("Moving avg:", self.ln_rolling)
        f.addRow("Line style:", self.ln_style)
        f.addRow("Line width:", self.ln_width)
        f.addRow("Marker:", self.ln_marker)
        f.addRow("", self.ln_extrema)
        return w

    # ------------------------------------------------------------------ public API
    def set_kind(self, kind: str):
        if kind in self._pages:
            self._kind = kind
            self.stack.setCurrentWidget(self._pages[kind])

    def set_columns(self, all_cols, num_cols):
        self._building = True
        for combo, cols in ((self.sc_size_col, num_cols), (self.sc_label_col, all_cols)):
            curr = combo_value(combo)
            combo.clear()
            combo.addItem(tr("common.none"), "None")
            combo.addItems(list(cols))
            set_combo_by_value(combo, curr)
        self._building = False

    def get_options(self, kind: str | None = None) -> dict:
        k = kind or self._kind
        raw = self._read_options(k)
        defaults = OPTION_DEFAULTS.get(k, {})
        return {key: val for key, val in raw.items() if defaults.get(key) != val}

    def _read_options(self, k: str) -> dict:
        if k == "scatter":
            return {
                "size_col": combo_value(self.sc_size_col),
                "size_min": self.sc_size_min.value(),
                "size_max": self.sc_size_max.value(),
                "marker": self.sc_marker.currentText(),
                "alpha": self.sc_alpha.value() / 100.0,
                "edge": self.sc_edge.isChecked(),
                "jitter_x": self.sc_jitter_x.value(),
                "jitter_y": self.sc_jitter_y.value(),
                "label_col": combo_value(self.sc_label_col),
                "trendline": self.sc_trend.currentText(),
                "trend_per_group": self.sc_trend_group.isChecked(),
                "trend_ci": self.sc_trend_ci.isChecked(),
                "conf_ellipse": self.sc_ellipse.isChecked(),
            }
        if k == "box":
            return {
                "whisker_mode": self.bx_whisker.currentText(),
                "box_width": self.bx_width.value(),
                "mean_marker": self.bx_mean_marker.isChecked(),
                "connect_means": self.bx_connect_means.isChecked(),
                "show_points": self.bx_points.isChecked(),
                "show_outliers": self.bx_outliers.isChecked(),
                "show_n": self.bx_show_n.isChecked(),
                "horizontal": self.bx_horizontal.isChecked(),
                "sort_by": self.bx_sort.currentText(),
            }
        if k == "bar":
            return {
                "agg": self.br_agg.currentText(),
                "error_bars": self.br_err.currentText(),
                "bar_mode": self.br_mode.currentText(),
                "sort_by": self.br_sort.currentText(),
                "bar_width": self.br_width.value(),
                "show_values": self.br_values.isChecked(),
                "horizontal": self.br_horizontal.isChecked(),
            }
        if k == "hist":
            return {
                "bin_method": self.hs_method.currentText(),
                "bins": self.hs_bins.value(),
                "norm": self.hs_norm.currentText(),
                "fit": self.hs_fit.currentText(),
                "hist_mode": self.hs_mode.currentText(),
                "bar_alpha": self.hs_alpha.value() / 100.0,
                "bar_edge": self.hs_edge.isChecked(),
                "show_capability": self.hs_cap.isChecked(),
                "lsl": self.hs_lsl.text().strip(),
                "target": self.hs_target.text().strip(),
                "usl": self.hs_usl.text().strip(),
                "shade_spec": self.hs_shade.isChecked(),
            }
        if k == "line":
            return {
                "agg": self.ln_agg.currentText(),
                "band": self.ln_band.currentText(),
                "line_mode": self.ln_mode.currentText(),
                "rolling": self.ln_rolling.value(),
                "line_style": self.ln_style.currentText(),
                "line_width": self.ln_width.value(),
                "marker": self.ln_marker.currentText(),
                "highlight_extrema": self.ln_extrema.isChecked(),
            }
        if k == "pie":
            return {
                "agg": self.pi_agg.currentText(),
                "hole_ratio": self.pi_hole.value() / 100.0,
                "top_n": self.pi_top_n.value(),
                "sort_by": self.pi_sort.currentText(),
                "start_angle": self.pi_start.value(),
                "label_mode": self.pi_labels.currentText(),
                "explode_top": self.pi_explode.isChecked(),
            }
        if k == "radar":
            return {
                "agg": self.rd_agg.currentText(),
                "norm": self.rd_norm.currentText(),
                "fill_alpha": self.rd_alpha.value() / 100.0,
                "line_width": self.rd_width.value(),
                "grid_rings": self.rd_rings.value(),
                "show_markers": self.rd_markers.isChecked(),
                "show_values": self.rd_values.isChecked(),
            }
        return {}

    def _build_pie(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        f.setContentsMargins(0, 0, 0, 0)
        f.setSpacing(4)
        self.pi_agg = QComboBox(); self.pi_agg.addItems(PIE_AGGS)
        self.pi_hole = QSpinBox(); self.pi_hole.setRange(0, 75); self.pi_hole.setValue(0); self.pi_hole.setSuffix(" %")
        self.pi_top_n = QSpinBox(); self.pi_top_n.setRange(0, 20); self.pi_top_n.setValue(8); self.pi_top_n.setSpecialValueText("All")
        self.pi_sort = QComboBox(); self.pi_sort.addItems(PIE_SORTS)
        self.pi_start = QSpinBox(); self.pi_start.setRange(0, 360); self.pi_start.setValue(90); self.pi_start.setSuffix("°")
        self.pi_labels = QComboBox(); self.pi_labels.addItems(PIE_LABELS)
        self.pi_explode = QCheckBox("Explode largest slice")
        for c in (self.pi_agg, self.pi_sort, self.pi_labels):
            c.currentIndexChanged.connect(self._emit)
        for s in (self.pi_hole, self.pi_top_n, self.pi_start):
            s.valueChanged.connect(self._emit)
        self.pi_explode.toggled.connect(self._emit)
        f.addRow("Aggregation:", self.pi_agg)
        f.addRow("Donut hole:", self.pi_hole)
        f.addRow("Top N slices:", self.pi_top_n)
        f.addRow("Sort slices:", self.pi_sort)
        f.addRow("Start angle:", self.pi_start)
        f.addRow("Slice labels:", self.pi_labels)
        f.addRow("", self.pi_explode)
        return w

    def _build_radar(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        f.setContentsMargins(0, 0, 0, 0)
        f.setSpacing(4)
        self.rd_agg = QComboBox(); self.rd_agg.addItems(RADAR_AGGS)
        self.rd_norm = QComboBox(); self.rd_norm.addItems(RADAR_NORMS)
        self.rd_alpha = QSpinBox(); self.rd_alpha.setRange(0, 85); self.rd_alpha.setValue(25); self.rd_alpha.setSuffix(" %")
        self.rd_width = QDoubleSpinBox(); self.rd_width.setRange(0.5, 6.0); self.rd_width.setValue(2.2); self.rd_width.setSingleStep(0.2); self.rd_width.setDecimals(1)
        self.rd_rings = QSpinBox(); self.rd_rings.setRange(2, 8); self.rd_rings.setValue(5)
        self.rd_markers = QCheckBox("Show vertex markers"); self.rd_markers.setChecked(True)
        self.rd_values = QCheckBox("Show raw values")
        for c in (self.rd_agg, self.rd_norm):
            c.currentIndexChanged.connect(self._emit)
        for s in (self.rd_alpha, self.rd_width, self.rd_rings):
            s.valueChanged.connect(self._emit)
        for ch in (self.rd_markers, self.rd_values):
            ch.toggled.connect(self._emit)
        f.addRow("Aggregation:", self.rd_agg)
        f.addRow("Normalization:", self.rd_norm)
        f.addRow("Fill opacity:", self.rd_alpha)
        f.addRow("Line width:", self.rd_width)
        f.addRow("Grid rings:", self.rd_rings)
        f.addRow("", self.rd_markers)
        f.addRow("", self.rd_values)
        return w

    def load_options(self, kind: str, opts: dict | None):
        opts = opts or {}
        self._building = True
        try:
            if kind == "scatter":
                self._set_combo(self.sc_size_col, opts.get("size_col", "None"))
                self.sc_size_min.setValue(int(opts.get("size_min", 4)))
                self.sc_size_max.setValue(int(opts.get("size_max", 24)))
                self._set_combo(self.sc_marker, opts.get("marker", "o"))
                self.sc_alpha.setValue(int(round(opts.get("alpha", 0.85) * 100)))
                self.sc_edge.setChecked(bool(opts.get("edge", False)))
                self.sc_jitter_x.setValue(float(opts.get("jitter_x", 0.0)))
                self.sc_jitter_y.setValue(float(opts.get("jitter_y", 0.0)))
                self._set_combo(self.sc_label_col, opts.get("label_col", "None"))
                self._set_combo(self.sc_trend, opts.get("trendline", "none"))
                self.sc_trend_group.setChecked(bool(opts.get("trend_per_group", False)))
                self.sc_trend_ci.setChecked(bool(opts.get("trend_ci", False)))
                self.sc_ellipse.setChecked(bool(opts.get("conf_ellipse", False)))
            elif kind == "box":
                self._set_combo(self.bx_whisker, opts.get("whisker_mode", "1.5*IQR"))
                self.bx_width.setValue(float(opts.get("box_width", 0.5)))
                self.bx_mean_marker.setChecked(bool(opts.get("mean_marker", False)))
                self.bx_connect_means.setChecked(bool(opts.get("connect_means", False)))
                self.bx_points.setChecked(bool(opts.get("show_points", False)))
                self.bx_outliers.setChecked(bool(opts.get("show_outliers", True)))
                self.bx_show_n.setChecked(bool(opts.get("show_n", False)))
                self.bx_horizontal.setChecked(bool(opts.get("horizontal", False)))
                self._set_combo(self.bx_sort, opts.get("sort_by", "none"))
            elif kind == "bar":
                self._set_combo(self.br_agg, opts.get("agg", "mean"))
                self._set_combo(self.br_err, opts.get("error_bars", "none"))
                self._set_combo(self.br_mode, opts.get("bar_mode", "grouped"))
                self._set_combo(self.br_sort, opts.get("sort_by", "none"))
                self.br_width.setValue(float(opts.get("bar_width", 0.6)))
                self.br_values.setChecked(bool(opts.get("show_values", False)))
                self.br_horizontal.setChecked(bool(opts.get("horizontal", False)))
            elif kind == "hist":
                method = opts.get("bin_method", "auto")
                self._set_combo(self.hs_method, method)
                self.hs_bins.setEnabled(method == "fixed")
                self.hs_bins.setValue(int(opts.get("bins", 20)))
                self._set_combo(self.hs_norm, opts.get("norm", "count"))
                self._set_combo(self.hs_fit, opts.get("fit", "none"))
                self._set_combo(self.hs_mode, opts.get("hist_mode", "overlay"))
                self.hs_alpha.setValue(int(round(opts.get("bar_alpha", 0.70) * 100)))
                self.hs_edge.setChecked(bool(opts.get("bar_edge", True)))
                self.hs_cap.setChecked(bool(opts.get("show_capability", True)))
                self.hs_lsl.setText(str(opts.get("lsl", "")))
                self.hs_target.setText(str(opts.get("target", "")))
                self.hs_usl.setText(str(opts.get("usl", "")))
                self.hs_shade.setChecked(bool(opts.get("shade_spec", False)))
            elif kind == "line":
                self._set_combo(self.ln_agg, opts.get("agg", "none"))
                self._set_combo(self.ln_band, opts.get("band", "none"))
                self._set_combo(self.ln_mode, opts.get("line_mode", "line"))
                self.ln_rolling.setValue(int(opts.get("rolling", 0)))
                self._set_combo(self.ln_style, opts.get("line_style", "solid"))
                self.ln_width.setValue(float(opts.get("line_width", 2.0)))
                self._set_combo(self.ln_marker, opts.get("marker", "o"))
                self.ln_extrema.setChecked(bool(opts.get("highlight_extrema", False)))
            elif kind == "pie":
                self._set_combo(self.pi_agg, opts.get("agg", "sum"))
                self.pi_hole.setValue(int(round(float(opts.get("hole_ratio", 0.0)) * 100)))
                self.pi_top_n.setValue(int(opts.get("top_n", 8)))
                self._set_combo(self.pi_sort, opts.get("sort_by", "value_desc"))
                self.pi_start.setValue(int(opts.get("start_angle", 90)))
                self._set_combo(self.pi_labels, opts.get("label_mode", "percent"))
                self.pi_explode.setChecked(bool(opts.get("explode_top", False)))
            elif kind == "radar":
                self._set_combo(self.rd_agg, opts.get("agg", "mean"))
                self._set_combo(self.rd_norm, opts.get("norm", "minmax"))
                self.rd_alpha.setValue(int(round(float(opts.get("fill_alpha", 0.25)) * 100)))
                self.rd_width.setValue(float(opts.get("line_width", 2.2)))
                self.rd_rings.setValue(int(opts.get("grid_rings", 5)))
                self.rd_markers.setChecked(bool(opts.get("show_markers", True)))
                self.rd_values.setChecked(bool(opts.get("show_values", False)))
        finally:
            self._building = False

    @staticmethod
    def _set_combo(combo: QComboBox, value: str):
        set_combo_by_value(combo, str(value))
