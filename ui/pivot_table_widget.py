"""Dedicated Excel-style Pivot Table Hub with drag-and-drop zones, chips, guided empty state, and heatmap."""
from __future__ import annotations

import numpy as np
import pandas as pd
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex, QMimeData, QSize, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QBrush, QDrag, QPainter, QCursor
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QPushButton, QComboBox, QSpinBox, QCheckBox,
    QTableView, QFormLayout, QGroupBox, QFileDialog, QMessageBox, QApplication,
    QHeaderView, QStackedWidget, QFrame, QAbstractItemView,
)

from analysis.pivot_engine import (
    PivotConfig, PivotResult, PivotError, compute_pivot, AGG_FUNCTIONS, NORMALIZE_MODES,
)
from utils.i18n import tr, combo_value, populate_translated_combo
from utils.theme_manager import ThemeManager

_MIME_PIVOT_COL = "application/x-quantyx-pivot-col"


# ------------------------------------------------------------------ Drag-and-Drop Field Lists
class _DraggableFieldsList(QListWidget):
    """Dataset column list showing type badges (123 / Abc / date) and supporting drag to Pivot zones."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragEnabled(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)

    def startDrag(self, supportedActions):
        item = self.currentItem()
        if item is None:
            return
        col = item.data(Qt.ItemDataRole.UserRole) or item.text()
        mime = QMimeData()
        mime.setData(_MIME_PIVOT_COL, col.encode("utf-8"))
        mime.setText(col)
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.DropAction.CopyAction)


class _DropZoneList(QListWidget):
    """Pivot bucket (Rows / Columns / Values) accepting drag-and-drop and rendering removable chips."""

    fields_changed = pyqtSignal()

    def __init__(self, accent: str, placeholder_key: str, parent=None):
        super().__init__(parent)
        self.accent = accent
        self.placeholder_key = placeholder_key
        self._is_dark = False
        self._drag_over = False
        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        self.setDropIndicatorShown(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSpacing(3)
        self.setMinimumHeight(62)
        self.setMaximumHeight(92)
        self._apply_zone_style()

    def field_names(self) -> list[str]:
        out = []
        for i in range(self.count()):
            it = self.item(i)
            out.append(it.data(Qt.ItemDataRole.UserRole) or it.text())
        return out

    def add_field(self, col_name: str, emit_signal: bool = True) -> bool:
        if not col_name or col_name in self.field_names():
            return False
        item = QListWidgetItem()
        item.setData(Qt.ItemDataRole.UserRole, col_name)
        item.setSizeHint(QSize(0, 28))
        self.addItem(item)

        chip = self._make_chip(col_name, item)
        self.setItemWidget(item, chip)
        self.viewport().update()
        if emit_signal:
            self.fields_changed.emit()
        return True

    def remove_field(self, col_name: str, emit_signal: bool = True):
        for i in range(self.count() - 1, -1, -1):
            it = self.item(i)
            if (it.data(Qt.ItemDataRole.UserRole) or it.text()) == col_name:
                self.takeItem(i)
        self.viewport().update()
        if emit_signal:
            self.fields_changed.emit()

    def _make_chip(self, col_name: str, item: QListWidgetItem) -> QWidget:
        w = QFrame()
        w.setObjectName("PivotChip")
        lay = QHBoxLayout(w)
        lay.setContentsMargins(8, 2, 4, 2)
        lay.setSpacing(6)

        lbl = QLabel(col_name)
        lbl.setStyleSheet("font-weight: 600; background: transparent; border: none;")
        lay.addWidget(lbl, stretch=1)

        btn_x = QPushButton("×")
        btn_x.setFixedSize(20, 20)
        btn_x.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_x.setStyleSheet(
            "QPushButton { border: none; border-radius: 10px; font-weight: bold; font-size: 13px; background: transparent; }"
            "QPushButton:hover { background-color: rgba(231, 76, 60, 0.22); color: #e74c3c; }"
        )
        btn_x.clicked.connect(lambda _c=False, c=col_name: self.remove_field(c))
        lay.addWidget(btn_x)

        bg = "rgba(255,255,255,0.08)" if self._is_dark else "rgba(52, 152, 219, 0.12)"
        fg = "#f1f5f9" if self._is_dark else "#1e293b"
        w.setStyleSheet(
            f"QFrame#PivotChip {{ background-color: {bg}; border: 1px solid {self.accent}; border-radius: 6px; color: {fg}; }}"
        )
        return w

    def refresh_chips_theme(self, is_dark: bool):
        self._is_dark = is_dark
        self._apply_zone_style()
        for i in range(self.count()):
            it = self.item(i)
            col = it.data(Qt.ItemDataRole.UserRole) or it.text()
            self.setItemWidget(it, self._make_chip(col, it))
        self.viewport().update()

    def _apply_zone_style(self):
        bg = "#25272b" if self._is_dark else "#f8fafc"
        border_col = self.accent if self._drag_over else ("#434850" if self._is_dark else "#cbd5e1")
        border_style = "solid" if self._drag_over else "dashed"
        self.setStyleSheet(
            f"QListWidget {{ background-color: {bg}; border: 1.5px {border_style} {border_col}; "
            f"border-radius: 8px; padding: 3px; }}"
        )

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.count() == 0:
            p = QPainter(self.viewport())
            p.setPen(QColor("#7f8c8d"))
            f = p.font()
            f.setItalic(True)
            f.setPointSize(9)
            p.setFont(f)
            p.drawText(self.viewport().rect().adjusted(8, 4, -8, -4),
                       Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                       tr(self.placeholder_key))
            p.end()

    def startDrag(self, supportedActions):
        item = self.currentItem()
        if item is None:
            return
        col = item.data(Qt.ItemDataRole.UserRole) or item.text()
        mime = QMimeData()
        mime.setData(_MIME_PIVOT_COL, col.encode("utf-8"))
        mime.setText(col)
        drag = QDrag(self)
        drag.setMimeData(mime)
        result = drag.exec(Qt.DropAction.MoveAction)
        if result == Qt.DropAction.MoveAction:
            self.remove_field(col)

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat(_MIME_PIVOT_COL) or event.mimeData().hasText():
            self._drag_over = True
            self._apply_zone_style()
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat(_MIME_PIVOT_COL) or event.mimeData().hasText():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._drag_over = False
        self._apply_zone_style()
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self._drag_over = False
        self._apply_zone_style()
        mime = event.mimeData()
        if mime.hasFormat(_MIME_PIVOT_COL):
            col = bytes(mime.data(_MIME_PIVOT_COL)).decode("utf-8")
        else:
            col = mime.text().strip()
        if col:
            # If dropped from another DropZoneList, accept as MoveAction so source removes it
            if event.source() is self:
                event.ignore()
                return
            self.add_field(col)
            if isinstance(event.source(), _DropZoneList):
                event.setDropAction(Qt.DropAction.MoveAction)
                event.accept()
            else:
                event.acceptProposedAction()


# ------------------------------------------------------------------ Pivot Result Table Model
class _PivotTableModel(QAbstractTableModel):
    """High-performance Qt table model with numeric formatting, Totals styling, and optional heatmap."""

    def __init__(self, df: pd.DataFrame, decimals: int = 2, is_percent: bool = False,
                 heatmap: bool = True, total_label: str = "Total", index_cols: int = 1):
        super().__init__()
        self._df = df
        self._decimals = decimals
        self._is_percent = is_percent
        self._heatmap = heatmap
        self._total_label = total_label
        self._index_cols = index_cols

        self._vmin, self._vmax = np.nan, np.nan
        if heatmap and not df.empty and df.shape[1] > index_cols:
            body_rows = df.iloc[:-1] if self._is_total_row(len(df) - 1) else df
            num_cols = [c for c in df.columns[index_cols:] if str(c) != total_label]
            if num_cols and not body_rows.empty:
                arr = body_rows[num_cols].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
                finite = arr[np.isfinite(arr)]
                if len(finite) >= 2:
                    self._vmin = float(np.min(finite))
                    self._vmax = float(np.max(finite))

    def _is_total_row(self, row: int) -> bool:
        if row < 0 or row >= len(self._df) or self._df.shape[1] == 0:
            return False
        return str(self._df.iloc[row, 0]) == self._total_label

    def _is_total_col(self, col: int) -> bool:
        if col < 0 or col >= self._df.shape[1]:
            return False
        return str(self._df.columns[col]) == self._total_label

    def rowCount(self, parent=QModelIndex()):
        return len(self._df)

    def columnCount(self, parent=QModelIndex()):
        return self._df.shape[1]

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            if orientation == Qt.Orientation.Horizontal:
                return str(self._df.columns[section])
            return str(section + 1)
        if role == Qt.ItemDataRole.FontRole and orientation == Qt.Orientation.Horizontal:
            f = QFont()
            f.setBold(True)
            return f
        return None

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        r, c = index.row(), index.column()
        val = self._df.iloc[r, c]
        is_tot = self._is_total_row(r) or self._is_total_col(c)

        if role == Qt.ItemDataRole.DisplayRole:
            if pd.isna(val):
                return ""
            if c >= self._index_cols and isinstance(val, (int, float, np.number)):
                fval = float(val)
                if self._is_percent:
                    return f"{fval:.{self._decimals}f}%"
                if abs(fval - round(fval)) < 1e-9 and self._decimals == 0:
                    return f"{int(round(fval)):,}"
                return f"{fval:,.{self._decimals}f}"
            return str(val)

        if role == Qt.ItemDataRole.TextAlignmentRole:
            if c >= self._index_cols:
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        if role == Qt.ItemDataRole.FontRole and (is_tot or c < self._index_cols):
            f = QFont()
            f.setBold(True)
            return f

        if role == Qt.ItemDataRole.BackgroundRole:
            if is_tot:
                return QBrush(QColor(232, 238, 245))
            if self._heatmap and c >= self._index_cols and isinstance(val, (int, float, np.number)):
                fval = float(val)
                if np.isfinite(fval) and np.isfinite(self._vmin) and self._vmax > self._vmin:
                    t = (fval - self._vmin) / (self._vmax - self._vmin)
                    red = int(255 - 125 * t)
                    green = int(255 - 70 * t)
                    blue = int(255 - 10 * t)
                    return QBrush(QColor(red, green, blue))

        if role == Qt.ItemDataRole.ForegroundRole:
            if is_tot or (self._heatmap and c >= self._index_cols and np.isfinite(self._vmin)):
                return QBrush(QColor(25, 25, 30))

        return None


# ------------------------------------------------------------------ Pivot Table Hub Widget
class PivotTableWidget(QWidget):
    """Dedicated Pivot Table Hub with drag-and-drop builder, guided empty state, auto-suggest, and export."""

    send_to_plots_requested = pyqtSignal(object)  # emits flat_df
    restore_original_requested = pyqtSignal()
    return_to_plots_requested = pyqtSignal()

    def __init__(self, data_manager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self._last_result: PivotResult | None = None
        self._all_cols: list[str] = []
        self._build_ui()
        self.apply_theme(ThemeManager.is_dark())

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(8)

        # --- Top Action Bar ---
        bar = QHBoxLayout()
        bar.setSpacing(8)

        self.btn_back_plots = QPushButton(tr("pivot.back_plots"))
        self.btn_back_plots.setStyleSheet("background-color: #2c3e50; color: white; font-weight: bold; padding: 6px 12px; border-radius: 5px;")
        self.btn_back_plots.clicked.connect(self.return_to_plots_requested.emit)
        bar.addWidget(self.btn_back_plots)

        self.btn_suggest = QPushButton(tr("pivot.suggest"))
        self.btn_suggest.setStyleSheet("background-color: #8e44ad; color: white; font-weight: bold; padding: 6px 12px; border-radius: 5px;")
        self.btn_suggest.clicked.connect(self.auto_suggest_pivot)
        bar.addWidget(self.btn_suggest)

        self.btn_refresh = QPushButton(tr("pivot.refresh"))
        self.btn_refresh.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 6px 12px; border-radius: 5px;")
        self.btn_refresh.clicked.connect(self.recompute)
        bar.addWidget(self.btn_refresh)

        self.btn_copy = QPushButton(tr("pivot.copy"))
        self.btn_copy.clicked.connect(self.copy_to_clipboard)
        bar.addWidget(self.btn_copy)

        self.btn_export = QPushButton(tr("pivot.export"))
        self.btn_export.clicked.connect(self.export_table)
        bar.addWidget(self.btn_export)

        bar.addSpacing(8)
        self.btn_send_plots = QPushButton(tr("pivot.send_plots"))
        self.btn_send_plots.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold; padding: 6px 12px; border-radius: 5px;")
        self.btn_send_plots.clicked.connect(self._on_send_to_plots)
        bar.addWidget(self.btn_send_plots)

        self.btn_restore = QPushButton(tr("pivot.restore"))
        self.btn_restore.setStyleSheet("background-color: #e67e22; color: white; font-weight: bold; padding: 6px 12px; border-radius: 5px;")
        self.btn_restore.clicked.connect(self.restore_original_requested.emit)
        self.btn_restore.hide()
        bar.addWidget(self.btn_restore)

        bar.addStretch()
        self.lbl_summary = QLabel("")
        self.lbl_summary.setStyleSheet("color: gray; font-size: 11px; font-weight: 600;")
        bar.addWidget(self.lbl_summary)
        root.addLayout(bar)

        # --- Main Splitter: Left Intuitive Builder | Right Guided Empty State / Table ---
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left Panel
        left = QWidget()
        left.setMinimumWidth(290)
        left.setMaximumWidth(400)
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 6, 0)
        left_lay.setSpacing(6)

        self.lbl_fields = QLabel(tr("pivot.fields"))
        self.lbl_fields.setStyleSheet("font-weight: bold; font-size: 12px;")
        left_lay.addWidget(self.lbl_fields)

        self.lbl_fields_hint = QLabel(tr("pivot.fields_hint"))
        self.lbl_fields_hint.setWordWrap(True)
        self.lbl_fields_hint.setStyleSheet("color: gray; font-size: 11px;")
        left_lay.addWidget(self.lbl_fields_hint)

        self.edit_search = QLineEdit()
        self.edit_search.setPlaceholderText(tr("calc.search_ph"))
        self.edit_search.textChanged.connect(self._filter_fields)
        left_lay.addWidget(self.edit_search)

        self.list_fields = _DraggableFieldsList()
        self.list_fields.setMinimumHeight(110)
        self.list_fields.setMaximumHeight(165)
        self.list_fields.itemDoubleClicked.connect(self._on_field_double_clicked)
        left_lay.addWidget(self.list_fields)

        # Quick add buttons
        add_row = QHBoxLayout()
        add_row.setSpacing(4)
        self.btn_add_row = QPushButton(tr("pivot.add_row"))
        self.btn_add_col = QPushButton(tr("pivot.add_col"))
        self.btn_add_val = QPushButton(tr("pivot.add_val"))
        self.btn_add_row.clicked.connect(lambda: self._add_selected_to(self.list_rows))
        self.btn_add_col.clicked.connect(lambda: self._add_selected_to(self.list_cols))
        self.btn_add_val.clicked.connect(lambda: self._add_selected_to(self.list_vals))
        add_row.addWidget(self.btn_add_row)
        add_row.addWidget(self.btn_add_col)
        add_row.addWidget(self.btn_add_val)
        left_lay.addLayout(add_row)

        # Drop Zones: Rows / Columns / Values
        self.lbl_rows = QLabel(tr("pivot.rows_hdr"))
        self.lbl_rows.setStyleSheet("font-weight: bold; color: #2980b9;")
        self.list_rows = _DropZoneList("#3498db", "pivot.drop_rows")
        self.list_rows.fields_changed.connect(self.recompute)
        left_lay.addWidget(self.lbl_rows)
        left_lay.addWidget(self.list_rows)

        self.lbl_cols = QLabel(tr("pivot.cols_hdr"))
        self.lbl_cols.setStyleSheet("font-weight: bold; color: #16a085;")
        self.list_cols = _DropZoneList("#16a085", "pivot.drop_cols")
        self.list_cols.fields_changed.connect(self.recompute)
        left_lay.addWidget(self.lbl_cols)
        left_lay.addWidget(self.list_cols)

        self.lbl_vals = QLabel(tr("pivot.vals_hdr"))
        self.lbl_vals.setStyleSheet("font-weight: bold; color: #8e44ad;")
        self.list_vals = _DropZoneList("#8e44ad", "pivot.drop_vals")
        self.list_vals.fields_changed.connect(self.recompute)
        left_lay.addWidget(self.lbl_vals)
        left_lay.addWidget(self.list_vals)

        # Options Group
        self.group_opts = QGroupBox(tr("pivot.options"))
        form = QFormLayout(self.group_opts)
        form.setContentsMargins(8, 8, 8, 8)
        form.setSpacing(5)

        self.combo_agg = QComboBox()
        populate_translated_combo(self.combo_agg, [(k, f"pivot.agg.{k}") for k in AGG_FUNCTIONS])
        self.combo_agg.currentIndexChanged.connect(self.recompute)
        self.lbl_agg = QLabel(tr("pivot.agg"))
        form.addRow(self.lbl_agg, self.combo_agg)

        self.combo_norm = QComboBox()
        populate_translated_combo(self.combo_norm, [(k, f"pivot.norm.{k}") for k in NORMALIZE_MODES])
        self.combo_norm.currentIndexChanged.connect(self.recompute)
        self.lbl_norm = QLabel(tr("pivot.show_as"))
        form.addRow(self.lbl_norm, self.combo_norm)

        self.spin_decimals = QSpinBox()
        self.spin_decimals.setRange(0, 6)
        self.spin_decimals.setValue(2)
        self.spin_decimals.valueChanged.connect(self.recompute)
        self.lbl_dec = QLabel(tr("pivot.decimals"))
        form.addRow(self.lbl_dec, self.spin_decimals)

        self.chk_margins = QCheckBox(tr("pivot.margins"))
        self.chk_margins.setChecked(True)
        self.chk_margins.toggled.connect(self.recompute)
        form.addRow("", self.chk_margins)

        self.chk_filtered = QCheckBox(tr("pivot.use_filtered"))
        self.chk_filtered.setChecked(True)
        self.chk_filtered.toggled.connect(self.recompute)
        form.addRow("", self.chk_filtered)

        self.chk_heatmap = QCheckBox(tr("pivot.heatmap"))
        self.chk_heatmap.setChecked(True)
        self.chk_heatmap.toggled.connect(self.recompute)
        form.addRow("", self.chk_heatmap)

        self.chk_fill_zero = QCheckBox(tr("pivot.fill_zero"))
        self.chk_fill_zero.setChecked(False)
        self.chk_fill_zero.toggled.connect(self.recompute)
        form.addRow("", self.chk_fill_zero)

        left_lay.addWidget(self.group_opts)

        self.btn_clear = QPushButton(tr("pivot.clear"))
        self.btn_clear.clicked.connect(self.clear_fields)
        left_lay.addWidget(self.btn_clear)
        left_lay.addStretch()

        splitter.addWidget(left)

        # Right Panel: Stacked Empty State Guide + Pivot TableView
        self.right_stack = QStackedWidget()

        # Page 0: Guided Empty State
        self.empty_card = QFrame()
        self.empty_card.setObjectName("PivotEmptyCard")
        e_outer = QVBoxLayout(self.empty_card)
        e_outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.empty_box = QFrame()
        self.empty_box.setObjectName("PivotEmptyBox")
        self.empty_box.setMaximumWidth(540)
        eb_lay = QVBoxLayout(self.empty_box)
        eb_lay.setContentsMargins(32, 28, 32, 28)
        eb_lay.setSpacing(12)

        self.lbl_empty_title = QLabel(tr("pivot.guide_title"))
        self.lbl_empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_empty_title.setStyleSheet("font-size: 19px; font-weight: bold;")
        eb_lay.addWidget(self.lbl_empty_title)

        self.lbl_empty_steps = QLabel(tr("pivot.guide_steps"))
        self.lbl_empty_steps.setWordWrap(True)
        self.lbl_empty_steps.setStyleSheet("font-size: 13px; line-height: 1.5;")
        eb_lay.addWidget(self.lbl_empty_steps)

        self.btn_empty_suggest = QPushButton(tr("pivot.suggest_big"))
        self.btn_empty_suggest.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_empty_suggest.setStyleSheet(
            "background-color: #8e44ad; color: white; font-weight: bold; font-size: 13px; "
            "padding: 10px 20px; border-radius: 8px;"
        )
        self.btn_empty_suggest.clicked.connect(self.auto_suggest_pivot)
        eb_lay.addWidget(self.btn_empty_suggest, alignment=Qt.AlignmentFlag.AlignCenter)

        e_outer.addWidget(self.empty_box)
        self.right_stack.addWidget(self.empty_card)

        # Page 1: Pivot Result Table
        self.table = QTableView()
        self.table.setAlternatingRowColors(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.right_stack.addWidget(self.table)

        splitter.addWidget(self.right_stack)
        splitter.setSizes([320, 820])
        root.addWidget(splitter, stretch=1)

    # ------------------------------------------------------------------ Theme & i18n
    def apply_theme(self, is_dark: bool):
        for zone in (self.list_rows, self.list_cols, self.list_vals):
            zone.refresh_chips_theme(is_dark)
        if is_dark:
            box_bg = "#2b2d30"
            border = "#3e4247"
            fg = "#e2e8f0"
        else:
            box_bg = "#ffffff"
            border = "#dbe2ea"
            fg = "#1e293b"
        self.empty_box.setStyleSheet(
            f"QFrame#PivotEmptyBox {{ background-color: {box_bg}; border: 1.5px solid {border}; "
            f"border-radius: 14px; color: {fg}; }}"
        )

    def retranslate_ui(self):
        self.btn_back_plots.setText(tr("pivot.back_plots"))
        self.btn_suggest.setText(tr("pivot.suggest"))
        self.btn_refresh.setText(tr("pivot.refresh"))
        self.btn_copy.setText(tr("pivot.copy"))
        self.btn_export.setText(tr("pivot.export"))
        self.btn_send_plots.setText(tr("pivot.send_plots"))
        self.btn_restore.setText(tr("pivot.restore"))
        self.lbl_fields.setText(tr("pivot.fields"))
        self.lbl_fields_hint.setText(tr("pivot.fields_hint"))
        self.edit_search.setPlaceholderText(tr("calc.search_ph"))
        self.btn_add_row.setText(tr("pivot.add_row"))
        self.btn_add_col.setText(tr("pivot.add_col"))
        self.btn_add_val.setText(tr("pivot.add_val"))
        self.lbl_rows.setText(tr("pivot.rows_hdr"))
        self.lbl_cols.setText(tr("pivot.cols_hdr"))
        self.lbl_vals.setText(tr("pivot.vals_hdr"))
        self.group_opts.setTitle(tr("pivot.options"))
        self.lbl_agg.setText(tr("pivot.agg"))
        self.lbl_norm.setText(tr("pivot.show_as"))
        self.lbl_dec.setText(tr("pivot.decimals"))
        populate_translated_combo(self.combo_agg, [(k, f"pivot.agg.{k}") for k in AGG_FUNCTIONS])
        populate_translated_combo(self.combo_norm, [(k, f"pivot.norm.{k}") for k in NORMALIZE_MODES])
        self.chk_margins.setText(tr("pivot.margins"))
        self.chk_filtered.setText(tr("pivot.use_filtered"))
        self.chk_heatmap.setText(tr("pivot.heatmap"))
        self.chk_fill_zero.setText(tr("pivot.fill_zero"))
        self.btn_clear.setText(tr("pivot.clear"))
        self.lbl_empty_title.setText(tr("pivot.guide_title"))
        self.lbl_empty_steps.setText(tr("pivot.guide_steps"))
        self.btn_empty_suggest.setText(tr("pivot.suggest_big"))
        for z in (self.list_rows, self.list_cols, self.list_vals):
            z.viewport().update()
        if self._last_result is not None:
            self.recompute()

    # ------------------------------------------------------------------ Field Management
    def update_columns(self):
        self._all_cols = self.data_manager.get_column_names()
        self._filter_fields(self.edit_search.text())
        col_set = set(self._all_cols)
        for zone in (self.list_rows, self.list_cols, self.list_vals):
            for name in list(zone.field_names()):
                if name not in col_set:
                    zone.remove_field(name, emit_signal=False)
        self.btn_restore.setVisible(bool(getattr(self.data_manager, "is_pivot_active", False)))

    def _col_badge(self, col: str) -> str:
        df = self.data_manager.df
        if df is None or col not in df.columns:
            return "Abc"
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            return "📅"
        if pd.api.types.is_numeric_dtype(df[col]):
            return "123"
        return "Abc"

    def _filter_fields(self, text: str):
        q = text.strip().lower()
        self.list_fields.clear()
        for c in self._all_cols:
            if not q or q in c.lower():
                badge = self._col_badge(c)
                it = QListWidgetItem(f"[{badge}]  {c}")
                it.setData(Qt.ItemDataRole.UserRole, c)
                self.list_fields.addItem(it)

    def _add_selected_to(self, target: _DropZoneList):
        item = self.list_fields.currentItem()
        if item is None:
            return
        col = item.data(Qt.ItemDataRole.UserRole) or item.text()
        target.add_field(col)

    def _on_field_double_clicked(self, item: QListWidgetItem):
        """Smart double-click: numeric -> Values; categorical/date -> Rows (or Columns if Rows already has 1+)."""
        col = item.data(Qt.ItemDataRole.UserRole) or item.text()
        df = self.data_manager.df
        is_num = df is not None and col in df.columns and pd.api.types.is_numeric_dtype(df[col])
        if is_num:
            self.list_vals.add_field(col)
        else:
            if len(self.list_rows.field_names()) == 0:
                self.list_rows.add_field(col)
            elif col not in self.list_rows.field_names():
                self.list_cols.add_field(col)

    def auto_suggest_pivot(self):
        """Automatically picks sensible Rows, optional Columns, and Values from the active dataset."""
        df = self.data_manager.filtered_df if (self.chk_filtered.isChecked() and self.data_manager.filtered_df is not None) else self.data_manager.df
        if df is None or df.empty:
            return

        # Pick categorical columns with reasonable cardinality (2..30)
        cat_cols = [
            c for c in df.columns
            if not pd.api.types.is_numeric_dtype(df[c]) and 2 <= df[c].nunique(dropna=True) <= 30
        ]
        # Fallback: low-cardinality numeric columns (e.g. Shift 1/2/3 or rounded columns!)
        if not cat_cols:
            cat_cols = [
                c for c in df.columns
                if str(c).lower() != "index" and 2 <= df[c].nunique(dropna=True) <= 15
            ]
        num_cols = [
            c for c in df.select_dtypes(include=[np.number]).columns
            if str(c).lower() != "index" and c not in cat_cols[:2]
        ]

        self.clear_fields()
        if cat_cols:
            self.list_rows.add_field(cat_cols[0], emit_signal=False)
            if len(cat_cols) >= 2:
                self.list_cols.add_field(cat_cols[1], emit_signal=False)
        elif num_cols:
            self.list_rows.add_field(num_cols[0], emit_signal=False)

        if num_cols:
            self.list_vals.add_field(num_cols[0], emit_signal=False)
        self.recompute()

    def clear_fields(self):
        self.list_rows.clear()
        self.list_cols.clear()
        self.list_vals.clear()
        self._last_result = None
        self.table.setModel(None)
        self.right_stack.setCurrentIndex(0)
        self.lbl_summary.setText("")

    # ------------------------------------------------------------------ Computation
    def build_config(self) -> PivotConfig:
        return PivotConfig(
            rows=self.list_rows.field_names(),
            columns=self.list_cols.field_names(),
            values=self.list_vals.field_names(),
            aggfunc=combo_value(self.combo_agg) or "mean",
            normalize=combo_value(self.combo_norm) or "none",
            margins=self.chk_margins.isChecked(),
            fill_zero=self.chk_fill_zero.isChecked(),
            decimals=self.spin_decimals.value(),
        )

    def recompute(self):
        df = self.data_manager.filtered_df if (self.chk_filtered.isChecked() and self.data_manager.filtered_df is not None) else self.data_manager.df
        if df is None or df.empty:
            self.table.setModel(None)
            self._last_result = None
            self.right_stack.setCurrentIndex(0)
            return

        cfg = self.build_config()
        if not cfg.rows and not cfg.columns:
            self.table.setModel(None)
            self._last_result = None
            self.right_stack.setCurrentIndex(0)
            self.lbl_summary.setText(tr("pivot.empty_hint"))
            return

        total_lbl = tr("pivot.total")
        try:
            res = compute_pivot(df, cfg, total_label=total_lbl)
        except PivotError as exc:
            self._last_result = None
            self.table.setModel(None)
            self.right_stack.setCurrentIndex(0)
            self.lbl_summary.setText(str(exc))
            return

        self._last_result = res
        idx_cols = max(1, len(cfg.rows))
        model = _PivotTableModel(
            res.display_df,
            decimals=cfg.decimals,
            is_percent=res.is_percent,
            heatmap=self.chk_heatmap.isChecked(),
            total_label=total_lbl,
            index_cols=idx_cols,
        )
        self.table.setModel(model)
        self.table.resizeColumnsToContents()
        self.right_stack.setCurrentIndex(1)
        self.lbl_summary.setText(tr("pivot.summary", rows=len(res.display_df), cols=res.display_df.shape[1]))

    # ------------------------------------------------------------------ Export & Send to Plots
    def copy_to_clipboard(self):
        if self._last_result is None:
            QMessageBox.warning(self, tr("common.warning"), tr("pivot.no_result"))
            return
        tsv = self._last_result.display_df.to_csv(sep="\t", index=False)
        QApplication.clipboard().setText(tsv)
        self.lbl_summary.setText(tr("pivot.copied_ok"))

    def export_table(self):
        if self._last_result is None:
            QMessageBox.warning(self, tr("common.warning"), tr("pivot.no_result"))
            return
        path, _ = QFileDialog.getSaveFileName(
            self, tr("pivot.export_title"), "pivot_table.xlsx",
            "Excel Files (*.xlsx);;CSV Files (*.csv)",
        )
        if not path:
            return
        try:
            if path.lower().endswith(".csv"):
                self._last_result.display_df.to_csv(path, index=False)
            else:
                self._last_result.display_df.to_excel(path, index=False)
            QMessageBox.information(self, tr("common.success"), tr("pivot.export_ok", file=path))
        except Exception as exc:
            QMessageBox.critical(self, tr("common.error"), str(exc))

    def _on_send_to_plots(self):
        if self._last_result is None or self._last_result.flat_df.empty:
            QMessageBox.warning(self, tr("common.warning"), tr("pivot.no_result"))
            return
        self.send_to_plots_requested.emit(self._last_result.flat_df)
