from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QSpinBox, QCheckBox,
                             QComboBox, QHBoxLayout, QLineEdit, QGroupBox, QFormLayout,
                             QInputDialog, QPushButton, QColorDialog)
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor, QFontDatabase

from plots.style import (PlotConfig, FontStyle, LOG_CAPABLE, KIND_BY_TAB, PALETTES, LEGEND_POSITIONS,
                         palette_colors, COLOR_MODES, MARKERS, GRID_STYLES,
                         BUILTIN_PRESETS, PRESET_PALETTES, list_all_presets, load_preset,
                         save_user_preset, delete_user_preset)
from widgets.collapsible import CollapsibleSection
from widgets.axis_editor import AxisEditor
from widgets.series_editor import SeriesEditor
from widgets.plot_options_editor import PlotOptionsEditor
from widgets.annotations_editor import AnnotationsEditor
from utils.i18n import tr, combo_value, set_combo_by_value, populate_translated_combo


class ColorPickerButton(QPushButton):
    colorChanged = pyqtSignal(str)

    def __init__(self, color="#000000", parent=None):
        super().__init__(parent)
        self.setFixedSize(24, 24)
        self.color = color
        self.update_style()
        self.clicked.connect(self.pick_color)

    def update_style(self):
        self.setStyleSheet(f"background-color: {self.color}; border: 1px solid gray; border-radius: 4px;")

    def pick_color(self):
        color = QColorDialog.getColor(QColor(self.color), self)
        if color.isValid():
            self.color = color.name()
            self.update_style()
            self.colorChanged.emit(self.color)


class PropertiesPanel(QWidget):
    properties_changed = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self._kind = "scatter"
        self._styled = True
        self._categories = []
        self.cat_color_pickers = {}

        # 0. Style Presets
        self.group_presets = QGroupBox("Style Preset")
        preset_layout = QHBoxLayout(self.group_presets)
        preset_layout.setContentsMargins(6, 4, 6, 4)
        self.combo_preset = QComboBox()
        self.combo_preset.setToolTip("Applies a built-in or saved local style preset.")
        self.btn_apply_preset = QPushButton("Apply")
        self.btn_apply_preset.setMaximumWidth(52)
        self.btn_apply_preset.clicked.connect(self.apply_selected_preset)
        self.btn_save_preset = QPushButton("Save...")
        self.btn_save_preset.setMaximumWidth(56)
        self.btn_save_preset.clicked.connect(self.save_current_preset)
        self.btn_del_preset = QPushButton("Del")
        self.btn_del_preset.setMaximumWidth(36)
        self.btn_del_preset.clicked.connect(self.delete_selected_preset)
        for w in (self.combo_preset, self.btn_apply_preset, self.btn_save_preset, self.btn_del_preset):
            preset_layout.addWidget(w)
        self.refresh_presets()
        self.layout.addWidget(self.group_presets)

        # 1. Correlation Matrix Colormap (only shown on Correlation Matrix tab)
        self.w_theme = QWidget()
        theme_layout = QHBoxLayout(self.w_theme)
        theme_layout.setContentsMargins(0, 0, 0, 0)
        self.lbl_theme = QLabel("Palette:")
        theme_layout.addWidget(self.lbl_theme)
        self.combo_theme = QComboBox()
        self.combo_theme.addItems(["viridis", "plasma", "inferno", "magma", "coolwarm"])
        self.combo_theme.setToolTip("Colormap palette for correlation heatmaps.")
        self.combo_theme.currentIndexChanged.connect(self.emit_changes)
        theme_layout.addWidget(self.combo_theme)
        self.layout.addWidget(self.w_theme)
        self.w_theme.hide()

        # 2. Plot Colors (Base color or Category palette + pickers)
        self.group_cat_colors = QGroupBox("Plot Colors")
        plot_colors_main_layout = QVBoxLayout(self.group_cat_colors)

        self.color_base = ColorPickerButton("#1f77b4")
        self.color_base.colorChanged.connect(self.emit_changes)
        self.base_color_widget = QWidget()
        base_layout = QFormLayout(self.base_color_widget)
        base_layout.setContentsMargins(0, 0, 0, 0)
        self._base_layout = base_layout
        base_layout.addRow("Base Plot Color:", self.color_base)

        self.combo_cat_palette = QComboBox()
        self.combo_cat_palette.addItems(list(PALETTES) + ["viridis", "plasma", "coolwarm"])
        self.combo_cat_palette.setToolTip("Palette used to color the categories (Color by / hue). Changing it resets the category colors.")
        self.combo_cat_palette.currentIndexChanged.connect(self._on_cat_palette_changed)
        self.cat_palette_widget = QWidget()
        pal_layout = QFormLayout(self.cat_palette_widget)
        pal_layout.setContentsMargins(0, 0, 0, 0)
        self._pal_layout = pal_layout
        pal_layout.addRow("Category palette:", self.combo_cat_palette)
        self.cat_palette_widget.hide()

        self.cat_colors_widget = QWidget()
        self.cat_colors_layout = QFormLayout(self.cat_colors_widget)
        self.cat_colors_layout.setContentsMargins(0, 0, 0, 0)

        plot_colors_main_layout.addWidget(self.base_color_widget)
        plot_colors_main_layout.addWidget(self.cat_palette_widget)
        plot_colors_main_layout.addWidget(self.cat_colors_widget)
        self.layout.addWidget(self.group_cat_colors)

        # 3. Plot Options (per-plot-type controls, including Point Size on Scatter & Means/Q1/Q3/X-Table on Boxplot)
        self.sec_options = CollapsibleSection("Plot Options", expanded=True)
        self.options_editor = PlotOptionsEditor()
        self.options_editor.changed.connect(self.emit_changes)
        self.spin_size = self.options_editor.sc_point_size
        self.sec_options.form.addRow(self.options_editor)

        # Boxplot annotation toggles placed directly inside the Boxplot page of PlotOptionsEditor
        box_form = self.options_editor._pages["box"].layout()
        self.chk_means = QCheckBox("Show Means")
        self.chk_means.setToolTip("Displays numerical mean annotations directly on each box in Boxplot.")
        self.chk_means.toggled.connect(self.emit_changes)
        self.color_means = ColorPickerButton("#000000")
        self.color_means.colorChanged.connect(self.emit_changes)
        self.w_means = self._make_check_color_row(self.chk_means, self.color_means)

        self.chk_q1 = QCheckBox("Show Q1 (Lower Box)")
        self.chk_q1.setToolTip("Displays numerical first quartile (Q1) annotations on each box in Boxplot.")
        self.chk_q1.toggled.connect(self.emit_changes)
        self.color_q1 = ColorPickerButton("#333333")
        self.color_q1.colorChanged.connect(self.emit_changes)
        self.w_q1 = self._make_check_color_row(self.chk_q1, self.color_q1)

        self.chk_q3 = QCheckBox("Show Q3 (Upper Box)")
        self.chk_q3.setToolTip("Displays numerical third quartile (Q3) annotations on each box in Boxplot.")
        self.chk_q3.toggled.connect(self.emit_changes)
        self.color_q3 = ColorPickerButton("#333333")
        self.color_q3.colorChanged.connect(self.emit_changes)
        self.w_q3 = self._make_check_color_row(self.chk_q3, self.color_q3)

        self.chk_xtable = QCheckBox("Show X-Axis Data Table")
        self.chk_xtable.setToolTip("Enables hierarchical statistical data table on the X-axis (Minitab style). Check multiple variables under 'All Variables' to nest categories.")
        self.chk_xtable.toggled.connect(self.emit_changes)

        box_form.addRow("", self.w_means)
        box_form.addRow("", self.w_q1)
        box_form.addRow("", self.w_q3)
        box_form.addRow("", self.chk_xtable)
        self.layout.addWidget(self.sec_options)

        # 4. Text & Figure (Title, X/Y Labels, Subtitle, Footnote, Font, Background)
        self.sec_text = CollapsibleSection("Text && Figure (advanced)")
        self.edit_title = QLineEdit(); self.edit_title.setPlaceholderText("Auto")
        self.edit_title.setToolTip("Custom plot title.")
        self.edit_title.editingFinished.connect(self.emit_changes)

        self.edit_xlabel = QLineEdit(); self.edit_xlabel.setPlaceholderText("Auto")
        self.edit_xlabel.setToolTip("Custom horizontal axis label (X).")
        self.edit_xlabel.editingFinished.connect(self.emit_changes)

        self.edit_ylabel = QLineEdit(); self.edit_ylabel.setPlaceholderText("Auto")
        self.edit_ylabel.setToolTip("Custom vertical axis label (Y).")
        self.edit_ylabel.editingFinished.connect(self.emit_changes)

        self.edit_subtitle = QLineEdit(); self.edit_subtitle.setPlaceholderText("None")
        self.edit_subtitle.editingFinished.connect(self.emit_changes)
        self.edit_footnote = QLineEdit(); self.edit_footnote.setPlaceholderText("None")
        self.edit_footnote.setToolTip("Note shown below the plot (e.g. data source).")
        self.edit_footnote.editingFinished.connect(self.emit_changes)
        self.spin_title_size = QSpinBox(); self.spin_title_size.setRange(0, 60)
        self.spin_title_size.setSpecialValueText("Auto"); self.spin_title_size.setSuffix(" pt")
        self.spin_title_size.valueChanged.connect(self.emit_changes)
        self.chk_title_bold = QCheckBox("Bold title")
        self.chk_title_bold.toggled.connect(self.emit_changes)
        self.combo_font = QComboBox()
        self.combo_font.addItem("(default)")
        self.combo_font.addItems(QFontDatabase.families())
        self.combo_font.setToolTip("Font family used by titles, labels and ticks.")
        self.combo_font.currentIndexChanged.connect(self.emit_changes)
        self.chk_bg = QCheckBox("Custom background")
        self.chk_bg.toggled.connect(self.emit_changes)
        self.color_bg = ColorPickerButton("#ffffff")
        self.color_bg.colorChanged.connect(self.emit_changes)
        w_bg = self._make_check_color_row(self.chk_bg, self.color_bg)

        self.sec_text.form.addRow("Title:", self.edit_title)
        self.sec_text.form.addRow("X Axis:", self.edit_xlabel)
        self.sec_text.form.addRow("Y Axis:", self.edit_ylabel)
        self.sec_text.form.addRow("Subtitle:", self.edit_subtitle)
        self.sec_text.form.addRow("Footnote:", self.edit_footnote)
        self.sec_text.form.addRow("Title size:", self.spin_title_size)
        self.sec_text.form.addRow("", self.chk_title_bold)
        self.sec_text.form.addRow("Font:", self.combo_font)
        self.sec_text.form.addRow("", w_bg)
        self.layout.addWidget(self.sec_text)

        # 5. Legend
        self.sec_legend = CollapsibleSection("Legend")
        self.chk_legend = QCheckBox("Show legend"); self.chk_legend.setChecked(True)
        self.chk_legend.toggled.connect(self.emit_changes)
        self.combo_legend_pos = QComboBox(); self.combo_legend_pos.addItems(LEGEND_POSITIONS)
        self.combo_legend_pos.setCurrentText("top-left")
        self.combo_legend_pos.currentIndexChanged.connect(self.emit_changes)
        self.spin_legend_size = QSpinBox(); self.spin_legend_size.setRange(0, 40)
        self.spin_legend_size.setSpecialValueText("Auto"); self.spin_legend_size.setSuffix(" pt")
        self.spin_legend_size.valueChanged.connect(self.emit_changes)
        self.spin_legend_cols = QSpinBox(); self.spin_legend_cols.setRange(1, 10)
        self.spin_legend_cols.valueChanged.connect(self.emit_changes)
        self.chk_legend_frame = QCheckBox("Frame"); self.chk_legend_frame.setChecked(True)
        self.chk_legend_frame.toggled.connect(self.emit_changes)
        self.sec_legend.form.addRow("", self.chk_legend)
        self.sec_legend.form.addRow("Position:", self.combo_legend_pos)
        self.sec_legend.form.addRow("Font size:", self.spin_legend_size)
        self.sec_legend.form.addRow("Columns:", self.spin_legend_cols)
        self.sec_legend.form.addRow("", self.chk_legend_frame)
        self.layout.addWidget(self.sec_legend)

        # 6. Continuous Color Scale (Scatter)
        self.sec_color = CollapsibleSection("Color scale (Scatter)")
        self.combo_color_mode = QComboBox(); self.combo_color_mode.addItems(COLOR_MODES)
        self.combo_color_mode.setToolTip("auto: numeric 'Color by' columns with many distinct values use a continuous scale + colorbar.")
        self.combo_colormap = QComboBox()
        self.combo_colormap.addItems(["viridis", "plasma", "inferno", "magma", "cividis", "coolwarm", "RdYlBu", "Spectral", "jet", "gray"])
        self.chk_cmap_reverse = QCheckBox("Reverse colormap")
        self.edit_vmin = QLineEdit(); self.edit_vmin.setPlaceholderText("Auto")
        self.edit_vmax = QLineEdit(); self.edit_vmax.setPlaceholderText("Auto")
        self.edit_cbar_label = QLineEdit(); self.edit_cbar_label.setPlaceholderText("Column name")
        self.combo_color_mode.currentIndexChanged.connect(self.emit_changes)
        self.combo_colormap.currentIndexChanged.connect(self.emit_changes)
        self.chk_cmap_reverse.toggled.connect(self.emit_changes)
        for e in (self.edit_vmin, self.edit_vmax, self.edit_cbar_label):
            e.editingFinished.connect(self.emit_changes)
        self.sec_color.form.addRow("Mode:", self.combo_color_mode)
        self.sec_color.form.addRow("Colormap:", self.combo_colormap)
        self.sec_color.form.addRow("", self.chk_cmap_reverse)
        self.sec_color.form.addRow("Min value:", self.edit_vmin)
        self.sec_color.form.addRow("Max value:", self.edit_vmax)
        self.sec_color.form.addRow("Colorbar label:", self.edit_cbar_label)
        self.layout.addWidget(self.sec_color)

        # 7. Series (Color by)
        self.sec_series = CollapsibleSection("Series (Color by)")
        self.series_editor = SeriesEditor()
        self.series_editor.changed.connect(self.emit_changes)
        self.sec_series.form.addRow(self.series_editor)
        self.sec_series.setVisible(False)
        self.layout.addWidget(self.sec_series)

        # 8. X Axis (advanced) — includes Grid X and Decimals X
        self.sec_x = CollapsibleSection("X Axis (advanced)")
        self.x_editor = AxisEditor(is_x=True)
        self.x_editor.changed.connect(self.emit_changes)
        self.chk_grid_x = self.x_editor.chk_grid
        self.spin_decimals_x = self.x_editor.spin_decimals
        self.sec_x.form.addRow(self.x_editor)
        self.layout.addWidget(self.sec_x)

        # 9. Y Axis (advanced) — includes Grid Y and Decimals Y
        self.sec_y = CollapsibleSection("Y Axis (advanced)")
        self.y_editor = AxisEditor(is_x=False)
        self.y_editor.changed.connect(self.emit_changes)
        self.chk_grid_y = self.y_editor.chk_grid
        self.spin_decimals_y = self.y_editor.spin_decimals
        self.sec_y.form.addRow(self.y_editor)
        self.layout.addWidget(self.sec_y)

        # 10. Y2 Axis (secondary)
        self.sec_y2 = CollapsibleSection("Y2 Axis (secondary)")
        self.edit_y2_label = QLineEdit(); self.edit_y2_label.setPlaceholderText("Auto")
        self.edit_y2_label.editingFinished.connect(self.emit_changes)
        self.color_y2 = ColorPickerButton("#ff7f0e")
        self.color_y2.colorChanged.connect(self.emit_changes)
        self.combo_y2_marker = QComboBox(); self.combo_y2_marker.addItems(MARKERS); self.combo_y2_marker.setCurrentText("t")
        self.combo_y2_marker.currentIndexChanged.connect(self.emit_changes)
        self.combo_y2_line = QComboBox(); self.combo_y2_line.addItems(GRID_STYLES)
        self.combo_y2_line.currentIndexChanged.connect(self.emit_changes)
        self.y2_editor = AxisEditor(is_x=False)
        self.y2_editor.chk_grid.setChecked(False)
        self.y2_editor.chk_grid.hide()
        self.y2_editor.spin_decimals.setValue(2)
        self.spin_decimals_y2 = self.y2_editor.spin_decimals
        self.y2_editor.set_log_enabled(False)
        self.y2_editor.changed.connect(self.emit_changes)
        self.sec_y2.form.addRow("Label:", self.edit_y2_label)
        self.sec_y2.form.addRow("Color:", self.color_y2)
        self.sec_y2.form.addRow("Marker:", self.combo_y2_marker)
        self.sec_y2.form.addRow("Line style:", self.combo_y2_line)
        self.sec_y2.form.addRow(self.y2_editor)
        self.layout.addWidget(self.sec_y2)

        # 11. References & Annotations (unlimited lines, bands, text notes)
        self.sec_annotations = CollapsibleSection("References && Annotations")
        self.annotations_editor = AnnotationsEditor()
        self.annotations_editor.changed.connect(self.emit_changes)
        self.sec_annotations.form.addRow(self.annotations_editor)
        self.layout.addWidget(self.sec_annotations)

        self.layout.addStretch()
        self.retranslate_ui()

    def retranslate_ui(self):
        def _lbl(form, field, key):
            lbl = form.labelForField(field)
            if lbl is not None:
                lbl.setText(tr(key))

        self.group_presets.setTitle(tr("props.preset.group"))
        self.combo_preset.setToolTip(tr("props.preset.tip"))
        self.btn_apply_preset.setText(tr("common.apply"))
        self.btn_save_preset.setText(tr("common.save"))
        self.btn_del_preset.setText(tr("common.delete"))
        self.lbl_theme.setText(tr("props.palette"))
        self.group_cat_colors.setTitle(tr("props.colors.group"))
        _lbl(self._base_layout, self.color_base, "props.colors.base")
        _lbl(self._pal_layout, self.combo_cat_palette, "props.colors.cat_palette")

        self.sec_options.set_title(tr("props.sec.options"))
        self.sec_text.set_title(tr("props.sec.text"))
        self.sec_legend.set_title(tr("props.sec.legend"))
        self.sec_color.set_title(tr("props.sec.color"))
        self.sec_series.set_title(tr("props.sec.series"))
        self.sec_x.set_title(tr("props.sec.x_axis"))
        self.sec_y.set_title(tr("props.sec.y_axis"))
        self.sec_y2.set_title(tr("props.sec.y2_axis"))
        self.sec_annotations.set_title(tr("props.sec.annotations"))

        # Boxplot checkboxes inside options_editor
        self.chk_means.setText(tr("opts.bx.show_means"))
        self.chk_q1.setText(tr("opts.bx.show_q1"))
        self.chk_q3.setText(tr("opts.bx.show_q3"))
        self.chk_xtable.setText(tr("opts.bx.show_xtable"))

        # Text & Figure
        _lbl(self.sec_text.form, self.edit_title, "props.title")
        _lbl(self.sec_text.form, self.edit_xlabel, "props.xlabel")
        _lbl(self.sec_text.form, self.edit_ylabel, "props.ylabel")
        _lbl(self.sec_text.form, self.edit_subtitle, "props.subtitle")
        _lbl(self.sec_text.form, self.edit_footnote, "props.footnote")
        _lbl(self.sec_text.form, self.spin_title_size, "props.title_size")
        _lbl(self.sec_text.form, self.combo_font, "props.font")
        self.edit_title.setPlaceholderText(tr("common.auto"))
        self.edit_xlabel.setPlaceholderText(tr("common.auto"))
        self.edit_ylabel.setPlaceholderText(tr("common.auto"))
        self.edit_subtitle.setPlaceholderText(tr("common.none"))
        self.edit_footnote.setPlaceholderText(tr("common.none"))
        self.spin_title_size.setSpecialValueText(tr("common.auto"))
        self.chk_title_bold.setText(tr("props.title_bold"))
        self.chk_bg.setText(tr("props.custom_bg"))
        if self.combo_font.count() > 0:
            self.combo_font.setItemData(0, "(default)")
            self.combo_font.setItemText(0, tr("common.default"))

        # Legend
        self.chk_legend.setText(tr("props.legend.show"))
        _lbl(self.sec_legend.form, self.combo_legend_pos, "props.legend.pos")
        _lbl(self.sec_legend.form, self.spin_legend_size, "props.legend.size")
        _lbl(self.sec_legend.form, self.spin_legend_cols, "props.legend.cols")
        self.spin_legend_size.setSpecialValueText(tr("common.auto"))
        self.chk_legend_frame.setText(tr("props.legend.frame"))
        populate_translated_combo(self.combo_legend_pos, [(p, f"legend.{p}") for p in LEGEND_POSITIONS])

        # Color scale
        _lbl(self.sec_color.form, self.combo_color_mode, "props.color.mode")
        _lbl(self.sec_color.form, self.combo_colormap, "props.color.colormap")
        self.chk_cmap_reverse.setText(tr("props.color.reverse"))
        _lbl(self.sec_color.form, self.edit_vmin, "props.color.vmin")
        _lbl(self.sec_color.form, self.edit_vmax, "props.color.vmax")
        _lbl(self.sec_color.form, self.edit_cbar_label, "props.color.label")
        self.edit_vmin.setPlaceholderText(tr("common.auto"))
        self.edit_vmax.setPlaceholderText(tr("common.auto"))
        self.edit_cbar_label.setPlaceholderText(tr("props.color.label_ph"))
        populate_translated_combo(self.combo_color_mode, [(m, f"color_mode.{m}") for m in COLOR_MODES])

        # Y2
        _lbl(self.sec_y2.form, self.edit_y2_label, "props.y2.label")
        _lbl(self.sec_y2.form, self.color_y2, "props.y2.color")
        _lbl(self.sec_y2.form, self.combo_y2_marker, "props.y2.marker")
        _lbl(self.sec_y2.form, self.combo_y2_line, "props.y2.line_style")
        self.edit_y2_label.setPlaceholderText(tr("common.auto"))
        populate_translated_combo(self.combo_y2_line, [(s, f"lstyle.{s}") for s in GRID_STYLES])

        # Sub-editors
        for ed in (self.options_editor, self.x_editor, self.y_editor, self.y2_editor,
                   self.series_editor, self.annotations_editor):
            ed.retranslate_ui()

    @staticmethod
    def _make_check_color_row(chk, picker):
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(chk)
        lay.addStretch()
        lay.addWidget(picker)
        return w

    def _set_visible(self, widget, visible):
        widget.setVisible(visible)
        label = self.sec_text.form.labelForField(widget)
        if label:
            label.setVisible(visible)

    def update_visibility(self, tab_idx):
        # 0: Scatter, 1: Hist, 2: Box, 3: Bar, 4: Line, 5: Parallel, 6: Corr, 7: I-MR, 8: ProbPlot, 9: Pie, 10: Radar
        is_polar = tab_idx in [9, 10]
        show_x = tab_idx not in [5, 6, 9, 10]
        show_y = tab_idx not in [1, 5, 6, 9, 10]
        self._set_visible(self.edit_xlabel, show_x)
        self._set_visible(self.edit_ylabel, show_y)

        styled = tab_idx in KIND_BY_TAB
        self._styled = styled
        self._refresh_series_visibility()
        self.group_presets.setVisible(styled)
        self.sec_options.setVisible(tab_idx in [0, 1, 2, 3, 4, 9, 10])
        self.sec_text.setVisible(True)
        self.sec_color.setVisible(tab_idx == 0)
        self.sec_legend.setVisible(styled)
        self.sec_x.setVisible(styled and not is_polar)
        self.sec_y.setVisible(styled and not is_polar)
        self.sec_y2.setVisible(tab_idx in [0, 4])
        self.sec_annotations.setVisible(styled and not is_polar)
        if styled:
            self.set_kind(KIND_BY_TAB[tab_idx])

        # Correlation heatmap palette
        self.w_theme.setVisible(tab_idx == 6)

        # Plot Colors
        has_cats = len(self.cat_color_pickers) > 0
        self.base_color_widget.setVisible(not has_cats)
        self.cat_palette_widget.setVisible(has_cats)
        self.group_cat_colors.setVisible(tab_idx != 6)

    @staticmethod
    def _float_or_none(text):
        try:
            return float(text.strip().replace(",", "."))
        except (ValueError, AttributeError):
            return None

    def _refresh_series_visibility(self):
        self.sec_series.setVisible(bool(self._styled and self._categories))

    def _on_cat_palette_changed(self):
        if self._categories:
            self.update_categorical_colors(self._categories, keep_colors=False)
        self.emit_changes()

    def update_categorical_colors(self, categories, keep_colors=True):
        while self.cat_colors_layout.count():
            item = self.cat_colors_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        previous = {k: p.color for k, p in self.cat_color_pickers.items()} if keep_colors else {}
        self.cat_color_pickers.clear()
        self._categories = list(categories) if categories else []
        self.series_editor.set_categories(self._categories)
        self._refresh_series_visibility()

        if not categories:
            self.cat_colors_widget.hide()
            self.cat_palette_widget.hide()
            self.base_color_widget.show()
            return

        self.base_color_widget.hide()
        self.cat_palette_widget.show()
        colors = palette_colors(self.combo_cat_palette.currentText(), len(categories))

        for i, cat in enumerate(categories):
            hex_color = previous.get(str(cat), colors[i])
            picker = ColorPickerButton(hex_color)
            picker.colorChanged.connect(self.emit_changes)
            self.cat_color_pickers[str(cat)] = picker
            self.cat_colors_layout.addRow(str(cat) + ":", picker)

        self.cat_colors_widget.show()

    # ------------------------------------------------------------------ style config binding
    def set_kind(self, kind):
        self._kind = kind
        self.options_editor.set_kind(kind)
        self.series_editor.set_kind(kind)
        self.x_editor.set_log_enabled("x" in LOG_CAPABLE.get(kind, ()))
        self.y_editor.set_log_enabled("y" in LOG_CAPABLE.get(kind, ()))

    def set_available_columns(self, all_cols, num_cols):
        self.options_editor.set_columns(all_cols, num_cols)

    # ------------------------------------------------------------------ presets
    def refresh_presets(self, select: str | None = None):
        curr = select or self.combo_preset.currentText()
        self.combo_preset.blockSignals(True)
        self.combo_preset.clear()
        self.combo_preset.addItems(list_all_presets())
        idx = self.combo_preset.findText(curr)
        if idx >= 0:
            self.combo_preset.setCurrentIndex(idx)
        self.combo_preset.blockSignals(False)

    def apply_selected_preset(self):
        name = self.combo_preset.currentText()
        if not name:
            return
        cfg = load_preset(name, self._kind)
        curr = self.build_config(self._kind)
        cfg.title.text = curr.title.text
        cfg.subtitle.text = curr.subtitle.text
        cfg.footnote.text = curr.footnote.text
        cfg.x_axis.label = curr.x_axis.label
        cfg.y_axis.label = curr.y_axis.label
        cfg.options = curr.options
        cfg.annotations = curr.annotations
        self.load_config(cfg)
        pal = PRESET_PALETTES.get(name)
        if pal and self.combo_cat_palette.findText(pal) >= 0:
            self.combo_cat_palette.setCurrentText(pal)
        self.emit_changes()

    def save_current_preset(self):
        name, ok = QInputDialog.getText(self, "Save Style Preset", "Preset name:")
        if ok and name.strip():
            save_user_preset(name.strip(), self.build_config(self._kind))
            self.refresh_presets(select=name.strip())

    def delete_selected_preset(self):
        name = self.combo_preset.currentText()
        if name and name not in BUILTIN_PRESETS:
            delete_user_preset(name)
            self.refresh_presets()

    def focus_section(self, name: str):
        mapping = {
            "options": self.sec_options,
            "text": self.sec_text,
            "legend": self.sec_legend,
            "color": self.sec_color,
            "series": self.sec_series,
            "x_axis": self.sec_x,
            "y_axis": self.sec_y,
            "y2_axis": self.sec_y2,
            "annotations": self.sec_annotations,
        }
        sec = mapping.get(name)
        if sec is not None and sec.isVisible():
            sec.set_expanded(True)
            return sec
        return None

    def build_config(self, kind=None):
        cfg = PlotConfig(kind=kind or self._kind)
        cfg.title.text = self.edit_title.text().strip()
        cfg.subtitle.text = self.edit_subtitle.text().strip()
        cfg.footnote.text = self.edit_footnote.text().strip()
        cfg.title.font = FontStyle(size=float(self.spin_title_size.value()) or None,
                                   bold=self.chk_title_bold.isChecked())
        family = combo_value(self.combo_font)
        cfg.figure.font_family = None if family == "(default)" else family
        cfg.figure.background = self.color_bg.color if self.chk_bg.isChecked() else None
        cfg.x_axis.label = self.edit_xlabel.text().strip()
        cfg.y_axis.label = self.edit_ylabel.text().strip()
        self.x_editor.apply_to(cfg.x_axis)
        self.y_editor.apply_to(cfg.y_axis)
        cfg.y2_axis.label = self.edit_y2_label.text().strip()
        self.y2_editor.apply_to(cfg.y2_axis)
        cfg.y2_axis.grid = False
        cfg.y2_color = self.color_y2.color
        cfg.y2_style.marker = self.combo_y2_marker.currentText()
        cfg.y2_style.line_style = combo_value(self.combo_y2_line)
        self.series_editor.apply_to(cfg)
        cfg.annotations = self.annotations_editor.get_annotations()
        cfg.options = self.options_editor.get_options(cfg.kind)
        cc = cfg.color
        cc.mode = combo_value(self.combo_color_mode)
        cc.colormap = self.combo_colormap.currentText()
        cc.reverse = self.chk_cmap_reverse.isChecked()
        cc.vmin = self._float_or_none(self.edit_vmin.text())
        cc.vmax = self._float_or_none(self.edit_vmax.text())
        cc.label = self.edit_cbar_label.text().strip()
        lg = cfg.legend
        lg.show = self.chk_legend.isChecked()
        lg.position = combo_value(self.combo_legend_pos)
        lg.font_size = float(self.spin_legend_size.value()) or None
        lg.columns = self.spin_legend_cols.value()
        lg.frame = self.chk_legend_frame.isChecked()
        return cfg

    def load_config(self, cfg):
        blocked = [self.edit_title, self.edit_subtitle, self.edit_footnote, self.spin_title_size,
                   self.chk_title_bold, self.combo_font, self.chk_bg, self.color_bg,
                   self.edit_xlabel, self.edit_ylabel]
        for w in blocked:
            w.blockSignals(True)
        self.edit_title.setText(cfg.title.text)
        self.edit_subtitle.setText(cfg.subtitle.text)
        self.edit_footnote.setText(cfg.footnote.text)
        self.spin_title_size.setValue(int(cfg.title.font.size or 0))
        self.chk_title_bold.setChecked(cfg.title.font.bold)
        idx = self.combo_font.findText(cfg.figure.font_family) if cfg.figure.font_family else 0
        self.combo_font.setCurrentIndex(max(0, idx))
        self.chk_bg.setChecked(cfg.figure.background is not None)
        if cfg.figure.background:
            self.color_bg.color = cfg.figure.background
            self.color_bg.update_style()
        self.edit_xlabel.setText(cfg.x_axis.label)
        self.edit_ylabel.setText(cfg.y_axis.label)
        for w in blocked:
            w.blockSignals(False)

        self.x_editor.load(cfg.x_axis)
        self.y_editor.load(cfg.y_axis)
        y2_widgets = [self.edit_y2_label, self.color_y2, self.combo_y2_marker, self.combo_y2_line]
        for w in y2_widgets:
            w.blockSignals(True)
        self.edit_y2_label.setText(cfg.y2_axis.label)
        self.color_y2.color = cfg.y2_color
        self.color_y2.update_style()
        self.combo_y2_marker.setCurrentText(cfg.y2_style.marker)
        set_combo_by_value(self.combo_y2_line, cfg.y2_style.line_style)
        for w in y2_widgets:
            w.blockSignals(False)
        self.y2_editor.load(cfg.y2_axis)
        self.series_editor.load(cfg)
        self.annotations_editor.load(cfg.annotations)
        self.options_editor.load_options(cfg.kind, cfg.options)

        color_widgets = [self.combo_color_mode, self.combo_colormap, self.chk_cmap_reverse,
                         self.edit_vmin, self.edit_vmax, self.edit_cbar_label]
        for w in color_widgets:
            w.blockSignals(True)
        set_combo_by_value(self.combo_color_mode, cfg.color.mode)
        self.combo_colormap.setCurrentText(cfg.color.colormap)
        self.chk_cmap_reverse.setChecked(cfg.color.reverse)
        self.edit_vmin.setText("" if cfg.color.vmin is None else f"{cfg.color.vmin:g}")
        self.edit_vmax.setText("" if cfg.color.vmax is None else f"{cfg.color.vmax:g}")
        self.edit_cbar_label.setText(cfg.color.label)
        for w in color_widgets:
            w.blockSignals(False)

        legend_widgets = [self.chk_legend, self.combo_legend_pos, self.spin_legend_size,
                          self.spin_legend_cols, self.chk_legend_frame]
        for w in legend_widgets:
            w.blockSignals(True)
        self.chk_legend.setChecked(cfg.legend.show)
        set_combo_by_value(self.combo_legend_pos, cfg.legend.position)
        self.spin_legend_size.setValue(int(cfg.legend.font_size or 0))
        self.spin_legend_cols.setValue(cfg.legend.columns)
        self.chk_legend_frame.setChecked(cfg.legend.frame)
        for w in legend_widgets:
            w.blockSignals(False)

    def get_current_properties(self):
        props = {
            'custom_title': self.edit_title.text().strip(),
            'custom_xlabel': self.edit_xlabel.text().strip(),
            'custom_ylabel': self.edit_ylabel.text().strip(),
            'limit_upper': '',
            'limit_lower': '',
            'show_means': self.chk_means.isChecked(),
            'show_q1': self.chk_q1.isChecked(),
            'show_q3': self.chk_q3.isChecked(),
            'show_xtable': self.chk_xtable.isChecked(),
            'decimals_x': self.spin_decimals_x.value(),
            'decimals_y': self.spin_decimals_y.value(),
            'color_base': self.color_base.color,
            'color_upper': '#FF0000',
            'color_lower': '#FF0000',
            'color_means': self.color_means.color,
            'color_q1': self.color_q1.color,
            'color_q3': self.color_q3.color,
            'point_size': self.spin_size.value(),
            'show_grid_x': self.chk_grid_x.isChecked(),
            'show_grid_y': self.chk_grid_y.isChecked(),
            'linear_regression': False,
            'palette': self.combo_theme.currentText(),
        }
        props['cat_colors'] = {cat: picker.color for cat, picker in self.cat_color_pickers.items()}
        props['style'] = self.build_config()
        return props

    def emit_changes(self):
        self.properties_changed.emit(self.get_current_properties())
