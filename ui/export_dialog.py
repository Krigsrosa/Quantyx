"""Publication export dialog: format (PNG/SVG/PDF), size, DPI and transparent background."""
from __future__ import annotations

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QComboBox, QDoubleSpinBox,
                             QSpinBox, QCheckBox, QDialogButtonBox)


class ExportPlotDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Export Plot (Publication Quality)")
        self.setMinimumWidth(340)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.combo_format = QComboBox()
        self.combo_format.addItems(["PNG (Raster)", "SVG (Vector)", "PDF (Vector)"])

        self.combo_units = QComboBox()
        self.combo_units.addItems(["cm", "inches"])
        self.combo_units.currentTextChanged.connect(self._on_units_changed)
        self._last_unit = "cm"

        self.spin_width = QDoubleSpinBox()
        self.spin_width.setRange(4.0, 100.0); self.spin_width.setValue(20.0); self.spin_width.setDecimals(1)

        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(4.0, 100.0); self.spin_height.setValue(12.5); self.spin_height.setDecimals(1)

        self.combo_dpi = QComboBox()
        self.combo_dpi.addItems(["150", "300", "600"])
        self.combo_dpi.setCurrentText("300")

        self.chk_transparent = QCheckBox("Transparent background")

        form.addRow("Format:", self.combo_format)
        form.addRow("Units:", self.combo_units)
        form.addRow("Width:", self.spin_width)
        form.addRow("Height:", self.spin_height)
        form.addRow("DPI (PNG):", self.combo_dpi)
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
        fmt_map = {0: "png", 1: "svg", 2: "pdf"}
        w = self.spin_width.value()
        h = self.spin_height.value()
        if self.combo_units.currentText() == "cm":
            w, h = w / 2.54, h / 2.54
        return {
            "ext": fmt_map[self.combo_format.currentIndex()],
            "width_in": w,
            "height_in": h,
            "dpi": int(self.combo_dpi.currentText()),
            "transparent": self.chk_transparent.isChecked(),
        }
