"""Editor for unlimited reference lines, shaded bands and text notes (PlotConfig.annotations)."""
from __future__ import annotations

import copy

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox,
                             QLineEdit, QListWidget, QPushButton, QSpinBox, QColorDialog)
from PyQt6.QtGui import QColor

from plots.style import Annotation, ANNOTATION_KINDS, GRID_STYLES
from utils.i18n import tr, combo_value, populate_translated_combo

_KIND_LABELS = {
    "hline": "Horizontal line (Y)",
    "vline": "Vertical line (X)",
    "hband": "Horizontal band (Y1..Y2)",
    "vband": "Vertical band (X1..X2)",
    "text": "Text note (X, Y)",
}


def _parse_num(txt):
    try:
        return float(str(txt).strip().replace(",", "."))
    except (ValueError, TypeError):
        return None


class AnnotationsEditor(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items: list[Annotation] = []
        self._color = "#d62728"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        self._form = form
        self.combo_kind = QComboBox()
        for k in ANNOTATION_KINDS:
            self.combo_kind.addItem(_KIND_LABELS[k], k)
        self.combo_kind.currentIndexChanged.connect(self._update_field_hints)

        self.edit_val1 = QLineEdit(); self.edit_val1.setPlaceholderText("Value / X / Min")
        self.edit_val2 = QLineEdit(); self.edit_val2.setPlaceholderText("Y / Max (band/text)")
        self.edit_label = QLineEdit(); self.edit_label.setPlaceholderText("Label / note text")
        self.combo_style = QComboBox(); self.combo_style.addItems(GRID_STYLES); self.combo_style.setCurrentText("dash")
        self.spin_alpha = QSpinBox(); self.spin_alpha.setRange(5, 90); self.spin_alpha.setValue(20); self.spin_alpha.setSuffix(" %")
        self.btn_color = QPushButton(); self.btn_color.setFixedSize(24, 24)
        self.btn_color.clicked.connect(self._pick_color)
        self._refresh_color_btn()

        row_style = QHBoxLayout()
        row_style.setContentsMargins(0, 0, 0, 0)
        row_style.addWidget(self.combo_style)
        row_style.addWidget(self.btn_color)

        form.addRow("Type:", self.combo_kind)
        form.addRow("Value / X:", self.edit_val1)
        form.addRow("Max / Y:", self.edit_val2)
        form.addRow("Label:", self.edit_label)
        form.addRow("Style / Color:", row_style)
        form.addRow("Band opacity:", self.spin_alpha)
        layout.addLayout(form)

        btns = QHBoxLayout()
        self.btn_add = QPushButton("+ Add")
        self.btn_remove = QPushButton("Remove")
        self.btn_clear = QPushButton("Clear")
        self.btn_add.clicked.connect(self.add_from_inputs)
        self.btn_remove.clicked.connect(self.remove_selected)
        self.btn_clear.clicked.connect(self.clear_all)
        for b in (self.btn_add, self.btn_remove, self.btn_clear):
            btns.addWidget(b)
        layout.addLayout(btns)

        self.list_widget = QListWidget()
        self.list_widget.setMaximumHeight(110)
        layout.addWidget(self.list_widget)
        self._update_field_hints()
        self.retranslate_ui()

    def retranslate_ui(self):
        for field, key in ((self.combo_kind, "ann.type"), (self.edit_val1, "ann.val1"),
                           (self.edit_val2, "ann.val2"), (self.edit_label, "ann.label"),
                           (self.spin_alpha, "ann.opacity")):
            lbl = self._form.labelForField(field)
            if lbl is not None:
                lbl.setText(tr(key))
        populate_translated_combo(self.combo_kind, [(k, f"ann.kind.{k}") for k in ANNOTATION_KINDS])
        populate_translated_combo(self.combo_style, [(s, f"lstyle.{s}") for s in GRID_STYLES])
        self.btn_add.setText(tr("ann.add"))
        self.btn_remove.setText(tr("common.remove"))
        self.btn_clear.setText(tr("common.clear"))

    def _refresh_color_btn(self):
        self.btn_color.setStyleSheet(f"background-color: {self._color}; border: 1px solid gray; border-radius: 4px;")

    def _pick_color(self):
        c = QColorDialog.getColor(QColor(self._color), self)
        if c.isValid():
            self._color = c.name()
            self._refresh_color_btn()

    def _update_field_hints(self):
        kind = self.combo_kind.currentData()
        needs_v2 = kind in ("hband", "vband", "text")
        self.edit_val2.setEnabled(needs_v2)
        self.spin_alpha.setEnabled(kind in ("hband", "vband"))

    # ------------------------------------------------------------------ actions
    def add_from_inputs(self):
        kind = self.combo_kind.currentData()
        v1 = _parse_num(self.edit_val1.text())
        if v1 is None:
            return
        v2 = _parse_num(self.edit_val2.text()) if kind in ("hband", "vband", "text") else None
        if kind in ("hband", "vband", "text") and v2 is None:
            return
        label = self.edit_label.text().strip()
        if kind == "text" and not label:
            return
        ann = Annotation(
            kind=kind, value=v1, value2=v2, label=label,
            color=self._color, line_style=combo_value(self.combo_style),
            alpha=self.spin_alpha.value() / 100.0,
        )
        self._items.append(ann)
        self._refresh_list()
        self.changed.emit()

    def remove_selected(self):
        row = self.list_widget.currentRow()
        if 0 <= row < len(self._items):
            self._items.pop(row)
            self._refresh_list()
            self.changed.emit()

    def clear_all(self):
        if not self._items:
            return
        self._items = []
        self._refresh_list()
        self.changed.emit()

    def _refresh_list(self):
        self.list_widget.clear()
        for ann in self._items:
            if ann.kind in ("hband", "vband"):
                desc = f"{ann.kind}: [{ann.value:g}, {ann.value2:g}]"
            elif ann.kind == "text":
                desc = f"text ({ann.value:g}, {ann.value2:g})"
            else:
                desc = f"{ann.kind}: {ann.value:g}"
            if ann.label:
                desc += f" — {ann.label}"
            self.list_widget.addItem(desc)

    # ------------------------------------------------------------------ binding
    def load(self, annotations: list[Annotation]):
        self._items = [copy.deepcopy(a) for a in (annotations or [])]
        self._refresh_list()

    def get_annotations(self) -> list[Annotation]:
        return [copy.deepcopy(a) for a in self._items]
