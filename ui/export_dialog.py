"""Publication export dialog: format (PNG/SVG/PDF), size, DPI and transparent background."""
from __future__ import annotations

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QComboBox, QDoubleSpinBox,
                             QSpinBox, QCheckBox, QDialogButtonBox)
from utils.i18n import tr, combo_value, populate_translated_combo


class ExportPlotDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("export.title"))
        self.setMinimumWidth(340)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.combo_format = QComboBox()
        populate_translated_combo(self.combo_format, [
            ("png", "export.fmt.png"), ("svg", "export.fmt.svg"), ("pdf", "export.fmt.pdf"),
        ])

        self.combo_units = QComboBox()
        populate_translated_combo(self.combo_units, [
            ("cm", "export.unit.cm"), ("inches", "export.unit.in"),
        ])
        self.combo_units.currentIndexChanged.connect(lambda _: self._on_units_changed(combo_value(self.combo_units)))
        self._last_unit = "cm"

        self.spin_width = QDoubleSpinBox()
        self.spin_width.setRange(4.0, 100.0); self.spin_width.setValue(20.0); self.spin_width.setDecimals(1)

        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(4.0, 100.0); self.spin_height.setValue(12.5); self.spin_height.setDecimals(1)

        self.combo_dpi = QComboBox()
        self.combo_dpi.addItems(["150", "300", "600"])
        self.combo_dpi.setCurrentText("300")

        self.chk_transparent = QCheckBox(tr("export.transparent"))

        form.addRow(tr("export.format"), self.combo_format)
        form.addRow(tr("export.units"), self.combo_units)
        form.addRow(tr("export.width"), self.spin_width)
        form.addRow(tr("export.height"), self.spin_height)
        form.addRow(tr("export.dpi"), self.combo_dpi)
        form.addRow("", self.chk_transparent)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_units_changed(self, unit: str):
        if unit == self._last_unit:
            return
        factor = 1.0 / 2.54 if unit == "inches" else 2.54
        self.spin_width.setValue(round(self.spin_width.value() * factor, 1))
        self.spin_height.setValue(round(self.spin_height.value() * factor, 1))
        self._last_unit = unit

    def get_settings(self) -> dict:
        w = self.spin_width.value()
        h = self.spin_height.value()
        if combo_value(self.combo_units) == "cm":
            w, h = w / 2.54, h / 2.54
        return {
            "ext": combo_value(self.combo_format),
            "width_in": w,
            "height_in": h,
            "dpi": int(self.combo_dpi.currentText()),
            "transparent": self.chk_transparent.isChecked(),
        }
