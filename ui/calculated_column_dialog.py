"""Calculated Columns dialog: safe Excel/Minitab-style formula editor with live preview."""
from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
    QPushButton, QListWidget, QListWidgetItem, QSplitter, QWidget,
    QTableWidget, QTableWidgetItem, QMessageBox, QComboBox, QHeaderView,
)

from analysis.formula_engine import evaluate_formula, FormulaError, FUNCTION_CATALOG
from utils.i18n import tr


class CalculatedColumnDialog(QDialog):
    """Interactive dialog to create, edit, preview, and delete calculated columns."""

    columns_changed = pyqtSignal()

    def __init__(self, data_manager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self.setWindowTitle(tr("calc.title"))
        self.resize(960, 650)
        self.setMinimumSize(760, 520)

        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(220)
        self._preview_timer.timeout.connect(self._update_preview)

        self._build_ui()
        self._populate_columns()
        self._populate_functions()
        self._refresh_existing()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(8)

        # --- Top row: Column Name + Existing Calculated Columns ---
        top = QHBoxLayout()
        top.addWidget(QLabel(tr("calc.col_name")))
        self.edit_name = QLineEdit()
        self.edit_name.setPlaceholderText(tr("calc.col_name_ph"))
        top.addWidget(self.edit_name, stretch=2)

        top.addSpacing(12)
        top.addWidget(QLabel(tr("calc.existing")))
        self.combo_existing = QComboBox()
        self.combo_existing.setMinimumWidth(160)
        self.combo_existing.currentIndexChanged.connect(self._on_existing_selected)
        top.addWidget(self.combo_existing, stretch=1)

        self.btn_delete = QPushButton(tr("calc.delete"))
        self.btn_delete.clicked.connect(self._on_delete)
        top.addWidget(self.btn_delete)
        root.addLayout(top)

        # --- Center 3-pane splitter: Columns | Formula | Functions ---
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Pane 1: Dataset columns
        p_cols = QWidget()
        l_cols = QVBoxLayout(p_cols)
        l_cols.setContentsMargins(0, 0, 0, 0)
        l_cols.addWidget(QLabel(tr("calc.columns_hdr")))
        self.edit_col_search = QLineEdit()
        self.edit_col_search.setPlaceholderText(tr("calc.search_ph"))
        self.edit_col_search.textChanged.connect(self._filter_columns)
        l_cols.addWidget(self.edit_col_search)
        self.list_cols = QListWidget()
        self.list_cols.itemDoubleClicked.connect(self._insert_column)
        l_cols.addWidget(self.list_cols)
        splitter.addWidget(p_cols)

        # Pane 2: Formula editor + quick operators
        p_expr = QWidget()
        l_expr = QVBoxLayout(p_expr)
        l_expr.setContentsMargins(4, 0, 4, 0)
        l_expr.addWidget(QLabel(tr("calc.formula_hdr")))

        op_row = QHBoxLayout()
        op_row.setSpacing(3)
        for tok in ("+", "-", "*", "/", "(", ")", ">", "<", "==", "if(, , )"):
            b = QPushButton(tok)
            b.setMaximumWidth(56 if len(tok) > 2 else 30)
            b.clicked.connect(lambda _c=False, t=tok: self._insert_text(f" {t} " if len(t) <= 2 else t))
            op_row.addWidget(b)
        op_row.addStretch()
        l_expr.addLayout(op_row)

        self.edit_formula = QPlainTextEdit()
        self.edit_formula.setFont(QFont("Consolas", 11))
        self.edit_formula.setPlaceholderText(tr("calc.formula_ph"))
        self.edit_formula.textChanged.connect(self._preview_timer.start)
        l_expr.addWidget(self.edit_formula)

        self.lbl_fn_help = QLabel(tr("calc.hint"))
        self.lbl_fn_help.setWordWrap(True)
        self.lbl_fn_help.setStyleSheet("color: gray; font-size: 11px;")
        l_expr.addWidget(self.lbl_fn_help)
        splitter.addWidget(p_expr)

        # Pane 3: Function catalog
        p_fns = QWidget()
        l_fns = QVBoxLayout(p_fns)
        l_fns.setContentsMargins(0, 0, 0, 0)
        l_fns.addWidget(QLabel(tr("calc.functions_hdr")))
        self.combo_fn_cat = QComboBox()
        self.combo_fn_cat.currentIndexChanged.connect(self._filter_functions)
        l_fns.addWidget(self.combo_fn_cat)
        self.list_fns = QListWidget()
        self.list_fns.currentItemChanged.connect(self._on_fn_selected)
        self.list_fns.itemDoubleClicked.connect(self._insert_function)
        l_fns.addWidget(self.list_fns)
        splitter.addWidget(p_fns)

        splitter.setSizes([210, 470, 240])
        root.addWidget(splitter, stretch=3)

        # --- Bottom: Live Preview ---
        prev_hdr = QHBoxLayout()
        prev_hdr.addWidget(QLabel(tr("calc.preview_hdr")))
        self.lbl_status = QLabel("")
        self.lbl_status.setStyleSheet("font-weight: bold;")
        prev_hdr.addWidget(self.lbl_status)
        prev_hdr.addStretch()
        root.addLayout(prev_hdr)

        self.table_preview = QTableWidget(0, 2)
        self.table_preview.setMaximumHeight(165)
        self.table_preview.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_preview.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        root.addWidget(self.table_preview, stretch=1)

        # --- Action buttons ---
        btns = QHBoxLayout()
        btns.addStretch()
        self.btn_apply = QPushButton(tr("calc.apply"))
        self.btn_apply.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold; padding: 6px 16px;")
        self.btn_apply.clicked.connect(self._on_apply)
        btns.addWidget(self.btn_apply)

        self.btn_close = QPushButton(tr("common.close"))
        self.btn_close.clicked.connect(self.accept)
        btns.addWidget(self.btn_close)
        root.addLayout(btns)

    # ------------------------------------------------------------------ Population
    def _populate_columns(self):
        self._all_cols = self.data_manager.get_column_names()
        self._filter_columns(self.edit_col_search.text())

    def _filter_columns(self, text: str):
        q = text.strip().lower()
        self.list_cols.clear()
        df = self.data_manager.df
        for col in self._all_cols:
            if q and q not in col.lower():
                continue
            dtype = str(df[col].dtype) if df is not None and col in df.columns else ""
            item = QListWidgetItem(f"{col}  ({dtype})")
            item.setData(Qt.ItemDataRole.UserRole, col)
            self.list_cols.addItem(item)

    def _populate_functions(self):
        cats = []
        for cat, *_ in FUNCTION_CATALOG:
            if cat not in cats:
                cats.append(cat)
        self.combo_fn_cat.blockSignals(True)
        self.combo_fn_cat.clear()
        self.combo_fn_cat.addItem(tr("calc.all_cats"), "ALL")
        for c in cats:
            self.combo_fn_cat.addItem(c, c)
        self.combo_fn_cat.blockSignals(False)
        self._filter_functions()

    def _filter_functions(self):
        sel_cat = self.combo_fn_cat.currentData() or "ALL"
        self.list_fns.clear()
        for cat, name, tmpl, desc in FUNCTION_CATALOG:
            if sel_cat != "ALL" and cat != sel_cat:
                continue
            item = QListWidgetItem(f"{name}()")
            item.setData(Qt.ItemDataRole.UserRole, (tmpl, desc))
            item.setToolTip(f"{tmpl}\n{desc}")
            self.list_fns.addItem(item)

    def _refresh_existing(self):
        self.combo_existing.blockSignals(True)
        self.combo_existing.clear()
        self.combo_existing.addItem(tr("calc.new_col"), None)
        for entry in self.data_manager.calculated_columns:
            self.combo_existing.addItem(entry["name"], entry)
        self.combo_existing.blockSignals(False)
        self.btn_delete.setEnabled(False)

    # ------------------------------------------------------------------ Interactions
    def _insert_text(self, text: str):
        self.edit_formula.insertPlainText(text)
        self.edit_formula.setFocus()

    def _insert_column(self, item: QListWidgetItem):
        col = item.data(Qt.ItemDataRole.UserRole)
        self._insert_text(f"[{col}]")

    def _on_fn_selected(self, curr: QListWidgetItem, _prev):
        if curr is None:
            return
        tmpl, desc = curr.data(Qt.ItemDataRole.UserRole)
        self.lbl_fn_help.setText(f"{tmpl}  —  {desc}")

    def _insert_function(self, item: QListWidgetItem):
        tmpl, _desc = item.data(Qt.ItemDataRole.UserRole)
        self._insert_text(tmpl)

    def _on_existing_selected(self, idx: int):
        entry = self.combo_existing.itemData(idx)
        if entry:
            self.edit_name.setText(entry["name"])
            self.edit_formula.setPlainText(entry["formula"])
            self.btn_delete.setEnabled(True)
        else:
            self.btn_delete.setEnabled(False)

    # ------------------------------------------------------------------ Preview & Apply
    def _update_preview(self):
        df = self.data_manager.df
        formula = self.edit_formula.toPlainText().strip()
        self.table_preview.setRowCount(0)
        if df is None or df.empty or not formula:
            self.lbl_status.setText("")
            return

        sample = df.head(50)
        try:
            res = evaluate_formula(sample, formula)
        except FormulaError as exc:
            self.lbl_status.setStyleSheet("color: #e74c3c; font-weight: bold;")
            self.lbl_status.setText(str(exc))
            return

        n_na = int(res.isna().sum())
        self.lbl_status.setStyleSheet("color: #27ae60; font-weight: bold;")
        self.lbl_status.setText(tr("calc.preview_ok", dtype=str(res.dtype), nulls=n_na))

        col_hdr = self.edit_name.text().strip() or tr("calc.result_hdr")
        self.table_preview.setHorizontalHeaderLabels([tr("calc.row_hdr"), col_hdr])
        n_show = min(10, len(res))
        self.table_preview.setRowCount(n_show)
        for i in range(n_show):
            self.table_preview.setItem(i, 0, QTableWidgetItem(str(sample.index[i])))
            val = res.iloc[i]
            val_str = f"{val:.6g}" if isinstance(val, float) else str(val)
            self.table_preview.setItem(i, 1, QTableWidgetItem(val_str))

    def _on_apply(self):
        name = self.edit_name.text().strip()
        formula = self.edit_formula.toPlainText().strip()
        if not name:
            QMessageBox.warning(self, tr("common.warning"), tr("calc.err_no_name"))
            return
        try:
            self.data_manager.add_calculated_column(name, formula)
        except FormulaError as exc:
            QMessageBox.critical(self, tr("common.error"), str(exc))
            return

        self._populate_columns()
        self._refresh_existing()
        self.lbl_status.setStyleSheet("color: #27ae60; font-weight: bold;")
        self.lbl_status.setText(tr("calc.created_ok", name=name))
        self.columns_changed.emit()

    def _on_delete(self):
        entry = self.combo_existing.currentData()
        if not entry:
            return
        name = entry["name"]
        if self.data_manager.remove_calculated_column(name):
            self.edit_name.clear()
            self.edit_formula.clear()
            self._populate_columns()
            self._refresh_existing()
            self.lbl_status.setStyleSheet("color: #e67e22; font-weight: bold;")
            self.lbl_status.setText(tr("calc.deleted_ok", name=name))
            self.columns_changed.emit()
