"""Table editor for per-series style (one row per category of the 'Color by' variable)."""
import copy
from dataclasses import asdict

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem, QComboBox,
                             QCheckBox, QSpinBox, QDoubleSpinBox, QPushButton, QHeaderView, QAbstractItemView)

from plots.style import SeriesStyle, MARKERS, GRID_STYLES, PlotConfig
from utils.i18n import tr

COLS = ["Show", "Label", "Marker", "Size", "Line", "Width", "Opacity"]
C_SHOW, C_LABEL, C_MARKER, C_SIZE, C_LINE, C_WIDTH, C_ALPHA = range(7)


class SeriesEditor(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cats = []                 # categories present in the data (str)
        self._styles = {}               # str(category) -> SeriesStyle
        self._order = []                # preferred order (str)
        self._kind = "scatter"
        self._building = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(C_LABEL, QHeaderView.ResizeMode.Stretch)
        self.table.setMinimumHeight(160)
        self.table.setToolTip("Row = category of 'Color by'. Select a row and use the arrows to change the order.")
        self.table.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.table)

        btns = QHBoxLayout()
        self.btn_up = QPushButton("▲ Up")
        self.btn_down = QPushButton("▼ Down")
        self.btn_reset = QPushButton("Reset")
        self.btn_up.clicked.connect(lambda: self._move(-1))
        self.btn_down.clicked.connect(lambda: self._move(1))
        self.btn_reset.clicked.connect(self._reset)
        for b in (self.btn_up, self.btn_down, self.btn_reset):
            btns.addWidget(b)
        layout.addLayout(btns)
        self.retranslate_ui()

    def retranslate_ui(self):
        headers = [tr("series.col.show"), tr("series.col.label"), tr("series.col.marker"),
                   tr("series.col.size"), tr("series.col.line"), tr("series.col.width"), tr("series.col.opacity")]
        self.table.setHorizontalHeaderLabels(headers)
        self.btn_up.setText(tr("series.up"))
        self.btn_down.setText(tr("series.down"))
        self.btn_reset.setText(tr("common.reset"))

    # ------------------------------------------------------------------ model
    def ordered_cats(self):
        rank = {c: i for i, c in enumerate(self._order)}
        known = sorted((c for c in self._cats if c in rank), key=lambda c: rank[c])
        return known + [c for c in self._cats if c not in rank]

    def set_categories(self, categories):
        self._cats = [str(c) for c in categories]
        self._rebuild()

    def set_kind(self, kind):
        self._kind = kind
        marker = kind in ("scatter", "line")
        line = kind == "line"
        for col, visible in ((C_MARKER, marker), (C_SIZE, marker), (C_LINE, line), (C_WIDTH, line)):
            self.table.setColumnHidden(col, not visible)

    def load(self, cfg: PlotConfig):
        self._styles = {k: copy.deepcopy(v) for k, v in cfg.series.items()}
        self._order = [str(c) for c in cfg.category_order]
        self._rebuild()

    def apply_to(self, cfg: PlotConfig):
        default = asdict(SeriesStyle())
        cfg.series = {k: copy.deepcopy(v) for k, v in self._styles.items() if asdict(v) != default}
        cfg.category_order = list(self._order)
        return cfg

    # ------------------------------------------------------------------ table
    def _rebuild(self, select=None):
        self._building = True
        cats = self.ordered_cats()
        self.table.setRowCount(len(cats))
        for r, cat in enumerate(cats):
            st = self._styles.get(cat, SeriesStyle())
            chk = QCheckBox(); chk.setChecked(st.visible)
            chk.toggled.connect(self._on_edit)
            self.table.setCellWidget(r, C_SHOW, chk)

            item = QTableWidgetItem(st.label or "")
            item.setData(Qt.ItemDataRole.UserRole, cat)
            item.setToolTip(f"Category: {cat}  (empty label = category name)")
            self.table.setItem(r, C_LABEL, item)

            marker = QComboBox(); marker.addItems(["Auto"] + list(MARKERS))
            marker.setCurrentText(st.marker if st.marker else "Auto")
            marker.currentIndexChanged.connect(self._on_edit)
            self.table.setCellWidget(r, C_MARKER, marker)

            size = QSpinBox(); size.setRange(0, 50); size.setSpecialValueText("Auto")
            size.setValue(int(st.marker_size or 0)); size.valueChanged.connect(self._on_edit)
            self.table.setCellWidget(r, C_SIZE, size)

            line = QComboBox(); line.addItems(GRID_STYLES); line.setCurrentText(st.line_style)
            line.currentIndexChanged.connect(self._on_edit)
            self.table.setCellWidget(r, C_LINE, line)

            width = QDoubleSpinBox(); width.setRange(0, 20); width.setSingleStep(0.5); width.setSpecialValueText("Auto")
            width.setValue(float(st.line_width or 0)); width.valueChanged.connect(self._on_edit)
            self.table.setCellWidget(r, C_WIDTH, width)

            alpha = QSpinBox(); alpha.setRange(0, 100); alpha.setSuffix(" %"); alpha.setSpecialValueText("Auto")
            alpha.setValue(int(round(st.alpha * 100)) if st.alpha is not None else 0)
            alpha.valueChanged.connect(self._on_edit)
            self.table.setCellWidget(r, C_ALPHA, alpha)
        self._building = False
        self.set_kind(self._kind)
        if select is not None and 0 <= select < len(cats):
            self.table.selectRow(select)

    def _read_row(self, r):
        cat = self.table.item(r, C_LABEL).data(Qt.ItemDataRole.UserRole)
        mk_txt = self.table.cellWidget(r, C_MARKER).currentText()
        st = SeriesStyle(
            visible=self.table.cellWidget(r, C_SHOW).isChecked(),
            label=self.table.item(r, C_LABEL).text().strip(),
            marker=None if mk_txt == "Auto" else mk_txt,
            marker_size=float(self.table.cellWidget(r, C_SIZE).value()) or None,
            line_style=self.table.cellWidget(r, C_LINE).currentText(),
            line_width=float(self.table.cellWidget(r, C_WIDTH).value()) or None,
            alpha=(self.table.cellWidget(r, C_ALPHA).value() / 100.0) or None,
        )
        return cat, st

    def _on_edit(self, *_):
        if self._building:
            return
        for r in range(self.table.rowCount()):
            cat, st = self._read_row(r)
            self._styles[cat] = st
        self.changed.emit()

    def _on_item_changed(self, _item):
        self._on_edit()

    def _move(self, delta):
        r = self.table.currentRow()
        cats = self.ordered_cats()
        n = r + delta
        if r < 0 or not (0 <= n < len(cats)):
            return
        cats[r], cats[n] = cats[n], cats[r]
        self._order = cats
        self._rebuild(select=n)
        self.changed.emit()

    def _reset(self):
        self._styles = {}
        self._order = []
        self._rebuild()
        self.changed.emit()
