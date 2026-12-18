"""Editor for the advanced options of one axis (bound to plots.style.AxisConfig)."""
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QWidget, QFormLayout, QLineEdit, QComboBox, QCheckBox, QSpinBox)

from plots.style import AxisConfig, TICK_FORMATS, GRID_STYLES, SCALES
from utils.i18n import tr, combo_value, set_combo_by_value, populate_translated_combo

_FORMAT_LABELS = {"fixed": "Fixed (decimals)", "sci": "Scientific", "percent": "Percent (x100)",
                  "thousands": "Thousands separator", "date": "Date", "auto": "Automatic"}


def _parse_float(text):
    try:
        return float(text.strip().replace(",", "."))
    except (ValueError, AttributeError):
        return None


class AxisEditor(QWidget):
    """Edits range, scale, tick format/rotation/step, minor ticks and grid look of one axis.

    Label, decimals and grid on/off stay in the main Properties panel (they predate this editor).
    """
    changed = pyqtSignal()

    def __init__(self, is_x=True, parent=None):
        super().__init__(parent)
        self.is_x = is_x
        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        self._form = form

        self.chk_grid = QCheckBox("Show Grid")
        self.chk_grid.setChecked(True)
        self.chk_grid.toggled.connect(self.changed)
        form.addRow("", self.chk_grid)

        self.spin_decimals = QSpinBox()
        self.spin_decimals.setRange(0, 10)
        self.spin_decimals.setValue(0)
        self.spin_decimals.setToolTip("Number of decimal places displayed on tick labels (0 to 10).")
        self.spin_decimals.valueChanged.connect(self.changed)
        form.addRow("Decimals:", self.spin_decimals)

        self.edit_min = QLineEdit(); self.edit_min.setPlaceholderText("Auto")
        self.edit_max = QLineEdit(); self.edit_max.setPlaceholderText("Auto")
        for e in (self.edit_min, self.edit_max):
            e.editingFinished.connect(self.changed)
        form.addRow("Min:", self.edit_min)
        form.addRow("Max:", self.edit_max)

        self.combo_scale = QComboBox()
        self.combo_scale.addItems(SCALES)
        self.combo_scale.setToolTip("Log scale is available for Scatter and Line plots.")
        self.combo_scale.currentIndexChanged.connect(self.changed)
        form.addRow("Scale:", self.combo_scale)

        self.chk_reverse = QCheckBox("Reverse axis")
        self.chk_reverse.toggled.connect(self.changed)
        form.addRow("", self.chk_reverse)

        self.combo_format = QComboBox()
        for key in TICK_FORMATS:
            self.combo_format.addItem(_FORMAT_LABELS[key], key)
        self.combo_format.currentIndexChanged.connect(self.changed)
        form.addRow("Tick format:", self.combo_format)

        self.edit_date_fmt = QLineEdit(); self.edit_date_fmt.setPlaceholderText("%Y-%m-%d")
        self.edit_date_fmt.setToolTip("strftime pattern used by date axes, e.g. %d/%m/%Y")
        self.edit_date_fmt.editingFinished.connect(self.changed)
        form.addRow("Date format:", self.edit_date_fmt)

        self.spin_rotation = QSpinBox(); self.spin_rotation.setRange(-90, 90); self.spin_rotation.setSingleStep(15)
        self.spin_rotation.setSuffix("°")
        self.spin_rotation.setToolTip("Tick label rotation (horizontal axis only).")
        self.spin_rotation.valueChanged.connect(self.changed)
        if is_x:
            form.addRow("Label rotation:", self.spin_rotation)

        self.edit_step = QLineEdit(); self.edit_step.setPlaceholderText("Auto")
        self.edit_step.setToolTip("Distance between major ticks.")
        self.edit_step.editingFinished.connect(self.changed)
        form.addRow("Major step:", self.edit_step)

        self.chk_minor = QCheckBox("Minor ticks / grid")
        self.chk_minor.setChecked(True)
        self.chk_minor.toggled.connect(self.changed)
        form.addRow("", self.chk_minor)

        self.spin_grid_alpha = QSpinBox(); self.spin_grid_alpha.setRange(0, 100); self.spin_grid_alpha.setSuffix(" %")
        self.spin_grid_alpha.setValue(30)
        self.spin_grid_alpha.valueChanged.connect(self.changed)
        form.addRow("Grid opacity:", self.spin_grid_alpha)

        self.combo_grid_style = QComboBox(); self.combo_grid_style.addItems(GRID_STYLES)
        self.combo_grid_style.currentIndexChanged.connect(self.changed)
        form.addRow("Grid style:", self.combo_grid_style)

        self.spin_tick_size = QSpinBox(); self.spin_tick_size.setRange(0, 40); self.spin_tick_size.setSpecialValueText("Auto")
        self.spin_tick_size.setSuffix(" pt")
        self.spin_tick_size.valueChanged.connect(self.changed)
        form.addRow("Tick font size:", self.spin_tick_size)

        self.spin_label_size = QSpinBox(); self.spin_label_size.setRange(0, 40); self.spin_label_size.setSpecialValueText("Auto")
        self.spin_label_size.setSuffix(" pt")
        self.spin_label_size.valueChanged.connect(self.changed)
        form.addRow("Label font size:", self.spin_label_size)
        self.retranslate_ui()

    def _set_row_label(self, field, text):
        lbl = self._form.labelForField(field)
        if lbl is not None:
            lbl.setText(text)

    def retranslate_ui(self):
        self.chk_grid.setText(tr("axis.show_grid"))
        self._set_row_label(self.spin_decimals, tr("axis.decimals"))
        self._set_row_label(self.edit_min, tr("axis.min"))
        self._set_row_label(self.edit_max, tr("axis.max"))
        self.edit_min.setPlaceholderText(tr("common.auto"))
        self.edit_max.setPlaceholderText(tr("common.auto"))
        self._set_row_label(self.combo_scale, tr("axis.scale"))
        populate_translated_combo(self.combo_scale, [(s, f"scale.{s}") for s in SCALES])
        self.chk_reverse.setText(tr("axis.reverse"))
        self._set_row_label(self.combo_format, tr("axis.tick_format"))
        populate_translated_combo(self.combo_format, [(k, f"fmt.{k}") for k in TICK_FORMATS])
        self._set_row_label(self.edit_date_fmt, tr("axis.date_format"))
        if self.is_x:
            self._set_row_label(self.spin_rotation, tr("axis.rotation"))
        self._set_row_label(self.edit_step, tr("axis.major_step"))
        self.edit_step.setPlaceholderText(tr("common.auto"))
        self.chk_minor.setText(tr("axis.minor"))
        self._set_row_label(self.spin_grid_alpha, tr("axis.grid_opacity"))
        self._set_row_label(self.combo_grid_style, tr("axis.grid_style"))
        populate_translated_combo(self.combo_grid_style, [(s, f"lstyle.{s}") for s in GRID_STYLES])
        self._set_row_label(self.spin_tick_size, tr("axis.tick_size"))
        self._set_row_label(self.spin_label_size, tr("axis.label_size"))
        self.spin_tick_size.setSpecialValueText(tr("common.auto"))
        self.spin_label_size.setSpecialValueText(tr("common.auto"))

    # ------------------------------------------------------------------ binding
    def set_log_enabled(self, enabled):
        self.combo_scale.setEnabled(enabled)
        if not enabled:
            self.combo_scale.blockSignals(True)
            set_combo_by_value(self.combo_scale, "linear")
            self.combo_scale.blockSignals(False)

    def load(self, cfg: AxisConfig):
        widgets = [self.chk_grid, self.spin_decimals, self.edit_min, self.edit_max, self.combo_scale, self.chk_reverse, self.combo_format,
                   self.edit_date_fmt, self.spin_rotation, self.edit_step, self.chk_minor,
                   self.spin_grid_alpha, self.combo_grid_style, self.spin_tick_size, self.spin_label_size]
        for w in widgets:
            w.blockSignals(True)
        self.chk_grid.setChecked(cfg.grid)
        self.spin_decimals.setValue(cfg.decimals)
        self.edit_min.setText("" if cfg.min is None else f"{cfg.min:g}")
        self.edit_max.setText("" if cfg.max is None else f"{cfg.max:g}")
        self.combo_scale.setCurrentIndex(max(0, self.combo_scale.findData(cfg.scale if self.combo_scale.isEnabled() else "linear")))
        self.chk_reverse.setChecked(cfg.reverse)
        self.combo_format.setCurrentIndex(max(0, self.combo_format.findData(cfg.tick_format)))
        self.edit_date_fmt.setText("" if cfg.date_format == "%Y-%m-%d" else cfg.date_format)
        self.spin_rotation.setValue(cfg.tick_rotation)
        self.edit_step.setText("" if not cfg.major_step else f"{cfg.major_step:g}")
        self.chk_minor.setChecked(cfg.minor_ticks)
        self.spin_grid_alpha.setValue(int(round(cfg.grid_alpha * 100)))
        set_combo_by_value(self.combo_grid_style, cfg.grid_style)
        self.spin_tick_size.setValue(int(cfg.tick_font.size or 0))
        self.spin_label_size.setValue(int(cfg.label_font.size or 0))
        for w in widgets:
            w.blockSignals(False)

    def apply_to(self, cfg: AxisConfig):
        cfg.grid = self.chk_grid.isChecked()
        cfg.decimals = self.spin_decimals.value()
        cfg.min = _parse_float(self.edit_min.text())
        cfg.max = _parse_float(self.edit_max.text())
        cfg.scale = combo_value(self.combo_scale) if self.combo_scale.isEnabled() else "linear"
        cfg.reverse = self.chk_reverse.isChecked()
        cfg.tick_format = combo_value(self.combo_format) or "fixed"
        cfg.date_format = self.edit_date_fmt.text().strip() or "%Y-%m-%d"
        cfg.tick_rotation = self.spin_rotation.value() if self.is_x else 0
        step = _parse_float(self.edit_step.text())
        cfg.major_step = step if step and step > 0 else None
        cfg.minor_ticks = self.chk_minor.isChecked()
        cfg.grid_alpha = self.spin_grid_alpha.value() / 100.0
        cfg.grid_style = combo_value(self.combo_grid_style)
        cfg.tick_font.size = float(self.spin_tick_size.value()) or None
        cfg.label_font.size = float(self.spin_label_size.value()) or None
        return cfg
