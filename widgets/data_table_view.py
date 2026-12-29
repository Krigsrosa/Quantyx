from __future__ import annotations

import numpy as np
import pandas as pd
from PyQt6.QtCore import QAbstractTableModel, Qt, QModelIndex, QPoint, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QTableView, QAbstractItemView, QMenu

from analysis.rounding import ROUNDING_POWERS, format_power10_badge, power10_step_label
from utils.i18n import tr


class PandasTableModel(QAbstractTableModel):
    """A custom Pandas table model to lazily load and display large DataFrames."""

    def __init__(self, data=None):
        super().__init__()
        self._data = pd.DataFrame() if data is None else data
        self._column_rounding: dict[str, int] = {}

    def update_data(self, data, column_rounding: dict[str, int] | None = None):
        self.beginResetModel()
        self._data = pd.DataFrame() if data is None else data
        if column_rounding is not None:
            self._column_rounding = dict(column_rounding)
        self.endResetModel()

    def set_column_rounding(self, column_rounding: dict[str, int]):
        self._column_rounding = dict(column_rounding or {})
        if self._data.shape[1] > 0:
            self.headerDataChanged.emit(Qt.Orientation.Horizontal, 0, self._data.shape[1] - 1)
            top_left = self.index(0, 0)
            bottom_right = self.index(max(0, self._data.shape[0] - 1), self._data.shape[1] - 1)
            self.dataChanged.emit(top_left, bottom_right)

    def rowCount(self, parent=QModelIndex()):
        return self._data.shape[0]

    def columnCount(self, parent=QModelIndex()):
        return self._data.shape[1]

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        val = self._data.iloc[index.row(), index.column()]
        if role == Qt.ItemDataRole.DisplayRole:
            if pd.isna(val):
                return ""
            if isinstance(val, (float, np.floating)):
                col_name = str(self._data.columns[index.column()])
                if col_name in self._column_rounding:
                    p = self._column_rounding[col_name]
                    if p >= 0:
                        return f"{val:.0f}"
                    return f"{val:.{-p}f}"
                return f"{val:.4f}"
            return str(val)
        elif role == Qt.ItemDataRole.TextAlignmentRole:
            if isinstance(val, (int, float, np.number)):
                return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            return Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal:
            col = str(self._data.columns[section])
            if role == Qt.ItemDataRole.DisplayRole:
                if col in self._column_rounding:
                    return f"{col} [{format_power10_badge(self._column_rounding[col])}]"
                return col
            if role == Qt.ItemDataRole.ToolTipRole:
                if col in self._column_rounding:
                    p = self._column_rounding[col]
                    return tr("round.header_tip_active", col=col, badge=format_power10_badge(p), step=power10_step_label(p))
                if pd.api.types.is_numeric_dtype(self._data.iloc[:, section]):
                    return tr("round.header_tip", col=col)
                return col
        elif orientation == Qt.Orientation.Vertical and role == Qt.ItemDataRole.DisplayRole:
            return str(self._data.index[section])
        return None


class DataTableView(QTableView):
    """Virtualized DataFrame table with click-on-column rounding menu (header click + right-click)."""

    round_column_requested = pyqtSignal(str, int, bool)  # (col_name, power, as_new_col)
    restore_column_requested = pyqtSignal(str)           # (col_name,)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table_model = PandasTableModel()
        self.setModel(self.table_model)

        # Option A: both single-click on column header AND right-click on header or cells open the menu
        header = self.horizontalHeader()
        header.setSectionsClickable(True)
        header.sectionClicked.connect(self._on_header_clicked)
        header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        header.customContextMenuRequested.connect(self._on_header_context_menu)

        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_cell_context_menu)

    def set_dataframe(self, df, column_rounding: dict[str, int] | None = None):
        self.table_model.update_data(df, column_rounding=column_rounding)
        self.resizeColumnsToContents()

    def set_column_rounding(self, column_rounding: dict[str, int]):
        self.table_model.set_column_rounding(column_rounding)
        self.resizeColumnsToContents()

    # ------------------------------------------------------------------ Column Rounding Menu
    def _on_header_clicked(self, section: int):
        header = self.horizontalHeader()
        x = header.sectionViewportPosition(section)
        pos = header.mapToGlobal(QPoint(x, header.height()))
        self._show_column_menu(section, pos)

    def _on_header_context_menu(self, pos: QPoint):
        header = self.horizontalHeader()
        section = header.logicalIndexAt(pos)
        if section >= 0:
            self._show_column_menu(section, header.mapToGlobal(pos))

    def _on_cell_context_menu(self, pos: QPoint):
        idx = self.indexAt(pos)
        if idx.isValid():
            self._show_column_menu(idx.column(), self.viewport().mapToGlobal(pos))

    def build_column_menu(self, section: int) -> QMenu | None:
        """Builds the rounding QMenu for column `section` (or None if out of bounds / non-numeric)."""
        df = self.table_model._data
        if df is None or df.empty or section < 0 or section >= df.shape[1]:
            return None
        col = str(df.columns[section])
        if not pd.api.types.is_numeric_dtype(df.iloc[:, section]):
            return None

        active_power = self.table_model._column_rounding.get(col)
        menu = QMenu(self)

        title_act = QAction(tr("round.menu_title", col=col), menu)
        title_act.setEnabled(False)
        menu.addAction(title_act)
        menu.addSeparator()

        # Direct in-place rounding actions
        for p in ROUNDING_POWERS:
            badge = format_power10_badge(p)
            step = power10_step_label(p)
            act = QAction(tr("round.opt_label", badge=badge, step=step), menu)
            act.setCheckable(True)
            act.setChecked(active_power == p)
            act.triggered.connect(lambda _c=False, c=col, pw=p: self.round_column_requested.emit(c, pw, False))
            menu.addAction(act)

        menu.addSeparator()

        # Round into a new column submenu
        sub_new = menu.addMenu(tr("round.as_new_col"))
        for p in ROUNDING_POWERS:
            badge = format_power10_badge(p)
            step = power10_step_label(p)
            act = QAction(tr("round.opt_label", badge=badge, step=step), sub_new)
            act.triggered.connect(lambda _c=False, c=col, pw=p: self.round_column_requested.emit(c, pw, True))
            sub_new.addAction(act)

        menu.addSeparator()

        # Restore original values
        act_restore = QAction(tr("round.restore"), menu)
        act_restore.setEnabled(active_power is not None)
        act_restore.triggered.connect(lambda _c=False, c=col: self.restore_column_requested.emit(c))
        menu.addAction(act_restore)

        return menu

    def _show_column_menu(self, section: int, global_pos: QPoint):
        menu = self.build_column_menu(section)
        if menu is not None:
            menu.exec(global_pos)
