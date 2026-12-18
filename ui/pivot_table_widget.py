"""Interactive Excel-style Pivot Table widget with conditional heatmap, export, and Send-to-Plots."""
from __future__ import annotations

import numpy as np
import pandas as pd
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QBrush
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QLabel, QLineEdit,
    QListWidget, QPushButton, QComboBox, QSpinBox, QCheckBox, QTableView,
    QFormLayout, QGroupBox, QFileDialog, QMessageBox, QApplication, QHeaderView,
)

from analysis.pivot_engine import (
    PivotConfig, PivotResult, PivotError, compute_pivot, AGG_FUNCTIONS, NORMALIZE_MODES,
)
from utils.i18n import tr, combo_value, populate_translated_combo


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

        # Precompute min/max of numeric body cells (excluding Total row/col) for heatmap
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
                    # Soft blue gradient readable with dark text
                    red = int(255 - 125 * t)
                    green = int(255 - 70 * t)
                    blue = int(255 - 10 * t)
                    return QBrush(QColor(red, green, blue))

        if role == Qt.ItemDataRole.ForegroundRole:
            if is_tot or (self._heatmap and c >= self._index_cols and np.isfinite(self._vmin)):
                return QBrush(QColor(25, 25, 30))

        return None


class PivotTableWidget(QWidget):
    """Interactive Pivot Table tab with field lists, aggregations, heatmap, export, and Send-to-Plots."""

    send_to_plots_requested = pyqtSignal(object)  # emits flat_df
    restore_original_requested = pyqtSignal()

    def __init__(self, data_manager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self._last_result: PivotResult | None = None
        self._all_cols: list[str] = []
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(6)

        # --- Top Action Bar ---
        bar = QHBoxLayout()
        self.btn_refresh = QPushButton(tr("pivot.refresh"))
        self.btn_refresh.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 5px 12px;")
        self.btn_refresh.clicked.connect(self.recompute)
        bar.addWidget(self.btn_refresh)

        self.btn_copy = QPushButton(tr("pivot.copy"))
        self.btn_copy.clicked.connect(self.copy_to_clipboard)
        bar.addWidget(self.btn_copy)

        self.btn_export = QPushButton(tr("pivot.export"))
        self.btn_export.clicked.connect(self.export_table)
        bar.addWidget(self.btn_export)

        bar.addSpacing(10)
        self.btn_send_plots = QPushButton(tr("pivot.send_plots"))
        self.btn_send_plots.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold; padding: 5px 12px;")
        self.btn_send_plots.clicked.connect(self._on_send_to_plots)
        bar.addWidget(self.btn_send_plots)

        self.btn_restore = QPushButton(tr("pivot.restore"))
        self.btn_restore.setStyleSheet("background-color: #e67e22; color: white; font-weight: bold; padding: 5px 12px;")
        self.btn_restore.clicked.connect(self.restore_original_requested.emit)
        self.btn_restore.hide()
        bar.addWidget(self.btn_restore)

        bar.addStretch()
        self.lbl_summary = QLabel("")
        self.lbl_summary.setStyleSheet("color: gray; font-size: 11px;")
        bar.addWidget(self.lbl_summary)
        root.addLayout(bar)

        # --- Main Splitter: Left Field Builder | Right Pivot Table ---
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left Panel
        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 4, 0)
        left_lay.setSpacing(6)

        self.lbl_fields = QLabel(tr("pivot.fields"))
        self.lbl_fields.setStyleSheet("font-weight: bold;")
        left_lay.addWidget(self.lbl_fields)

        self.edit_search = QLineEdit()
        self.edit_search.setPlaceholderText(tr("calc.search_ph"))
        self.edit_search.textChanged.connect(self._filter_fields)
        left_lay.addWidget(self.edit_search)

        self.list_fields = QListWidget()
        self.list_fields.setMaximumHeight(130)
        left_lay.addWidget(self.list_fields)

        # Quick add buttons
        add_row = QHBoxLayout()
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

        # Rows / Columns / Values buckets
        self.lbl_rows = QLabel(tr("pivot.rows"))
        self.list_rows = QListWidget()
        self.list_rows.setMaximumHeight(68)
        self.list_rows.itemDoubleClicked.connect(lambda it: self._remove_item(self.list_rows, it))
        left_lay.addWidget(self.lbl_rows)
        left_lay.addWidget(self.list_rows)

        self.lbl_cols = QLabel(tr("pivot.columns"))
        self.list_cols = QListWidget()
        self.list_cols.setMaximumHeight(68)
        self.list_cols.itemDoubleClicked.connect(lambda it: self._remove_item(self.list_cols, it))
        left_lay.addWidget(self.lbl_cols)
        left_lay.addWidget(self.list_cols)

        self.lbl_vals = QLabel(tr("pivot.values"))
        self.list_vals = QListWidget()
        self.list_vals.setMaximumHeight(68)
        self.list_vals.itemDoubleClicked.connect(lambda it: self._remove_item(self.list_vals, it))
        left_lay.addWidget(self.lbl_vals)
        left_lay.addWidget(self.list_vals)

        # Options Group
        self.group_opts = QGroupBox(tr("pivot.options"))
        form = QFormLayout(self.group_opts)
        form.setContentsMargins(6, 6, 6, 6)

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

        # Right Panel: Table View
        self.table = QTableView()
        self.table.setAlternatingRowColors(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(False)
        splitter.addWidget(self.table)

        splitter.setSizes([280, 760])
        root.addWidget(splitter, stretch=1)

    # ------------------------------------------------------------------ i18n
    def retranslate_ui(self):
        self.btn_refresh.setText(tr("pivot.refresh"))
        self.btn_copy.setText(tr("pivot.copy"))
        self.btn_export.setText(tr("pivot.export"))
        self.btn_send_plots.setText(tr("pivot.send_plots"))
        self.btn_restore.setText(tr("pivot.restore"))
        self.lbl_fields.setText(tr("pivot.fields"))
        self.edit_search.setPlaceholderText(tr("calc.search_ph"))
        self.btn_add_row.setText(tr("pivot.add_row"))
        self.btn_add_col.setText(tr("pivot.add_col"))
        self.btn_add_val.setText(tr("pivot.add_val"))
        self.lbl_rows.setText(tr("pivot.rows"))
        self.lbl_cols.setText(tr("pivot.columns"))
        self.lbl_vals.setText(tr("pivot.values"))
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
        if self._last_result is not None:
            self.recompute()

    # ------------------------------------------------------------------ Field management
    def update_columns(self):
        self._all_cols = self.data_manager.get_column_names()
        self._filter_fields(self.edit_search.text())
        col_set = set(self._all_cols)
        for lw in (self.list_rows, self.list_cols, self.list_vals):
            for i in range(lw.count() - 1, -1, -1):
                if lw.item(i).text() not in col_set:
                    lw.takeItem(i)
        self.btn_restore.setVisible(bool(getattr(self.data_manager, "is_pivot_active", False)))

    def _filter_fields(self, text: str):
        q = text.strip().lower()
        self.list_fields.clear()
        for c in self._all_cols:
            if not q or q in c.lower():
                self.list_fields.addItem(c)

    def _add_selected_to(self, target: QListWidget):
        item = self.list_fields.currentItem()
        if item is None:
            return
        name = item.text()
        existing = [target.item(i).text() for i in range(target.count())]
        if name not in existing:
            target.addItem(name)
            self.recompute()

    def _remove_item(self, lw: QListWidget, item):
        row = lw.row(item)
        if row >= 0:
            lw.takeItem(row)
            self.recompute()

    def clear_fields(self):
        self.list_rows.clear()
        self.list_cols.clear()
        self.list_vals.clear()
        self._last_result = None
        self.table.setModel(None)
        self.lbl_summary.setText("")

    # ------------------------------------------------------------------ Computation
    def build_config(self) -> PivotConfig:
        return PivotConfig(
            rows=[self.list_rows.item(i).text() for i in range(self.list_rows.count())],
            columns=[self.list_cols.item(i).text() for i in range(self.list_cols.count())],
            values=[self.list_vals.item(i).text() for i in range(self.list_vals.count())],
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
            return

        cfg = self.build_config()
        if not cfg.rows and not cfg.columns:
            self.table.setModel(None)
            self._last_result = None
            self.lbl_summary.setText(tr("pivot.empty_hint"))
            return

        total_lbl = tr("pivot.total")
        try:
            res = compute_pivot(df, cfg, total_label=total_lbl)
        except PivotError as exc:
            self._last_result = None
            self.table.setModel(None)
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
