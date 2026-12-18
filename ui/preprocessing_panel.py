from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QGroupBox, QFormLayout, 
                             QComboBox, QPushButton, QLabel, QMessageBox, QListWidget, QAbstractItemView)
from PyQt6.QtCore import Qt, pyqtSignal
import pandas as pd
from utils.i18n import tr, combo_value, populate_translated_combo

class MultiSelectComboBox(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        self.setMaximumHeight(100)

class PreprocessingPanel(QWidget):
    # Signals for actions
    impute_requested = pyqtSignal(list, str) # columns, method
    scale_requested = pyqtSignal(list, str) # columns, method
    auto_outlier_requested = pyqtSignal()
    remove_outliers_requested = pyqtSignal()
    clear_outliers_requested = pyqtSignal()
    return_to_plots_requested = pyqtSignal()
    
    def __init__(self, data_manager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self.layout = QVBoxLayout(self)
        
        self.setup_ui()
        
    def setup_ui(self):
        # --- Top Button ---
        self.btn_return = QPushButton(tr("prep.return"))
        self.btn_return.setToolTip("Returns to the main plotting environment with the cleaned dataset.")
        self.btn_return.setStyleSheet("background-color: #2ecc71; color: white; font-weight: bold; font-size: 14px; padding: 10px;")
        self.btn_return.clicked.connect(self.return_to_plots_requested.emit)
        self.layout.addWidget(self.btn_return)
        
        # --- Imputation ---
        self.group_impute = QGroupBox(tr("prep.group_impute"))
        lay_impute = QVBoxLayout(self.group_impute)
        
        self.lbl_impute_cols = QLabel(tr("prep.select_num"))
        lay_impute.addWidget(self.lbl_impute_cols)
        self.list_impute_cols = MultiSelectComboBox()
        self.list_impute_cols.setToolTip("Select numeric columns containing missing values (NaN) to apply imputation.")
        lay_impute.addWidget(self.list_impute_cols)
        
        form_impute = QFormLayout()
        self.combo_impute_method = QComboBox()
        populate_translated_combo(self.combo_impute_method, [
            ("Mean", "prep.imp.Mean"), ("Median", "prep.imp.Median"),
            ("Mode", "prep.imp.Mode"), ("KNN", "prep.imp.KNN"),
        ])
        self.combo_impute_method.setToolTip("Imputation strategy:\n• Mean: Arithmetic mean.\n• Median: Robust against skewed distributions.\n• Mode: Most frequent value.\n• KNN: Multivariate imputation based on 5 nearest neighbors.")
        self.lbl_impute_method = QLabel(tr("prep.method"))
        form_impute.addRow(self.lbl_impute_method, self.combo_impute_method)
        lay_impute.addLayout(form_impute)
        
        self.btn_impute = QPushButton(tr("prep.apply_impute"))
        self.btn_impute.setToolTip("Applies the selected imputation strategy in the background.")
        self.btn_impute.clicked.connect(self.on_impute_clicked)
        lay_impute.addWidget(self.btn_impute)
        self.layout.addWidget(self.group_impute)
        
        # --- Scaling ---
        self.group_scale = QGroupBox(tr("prep.group_scale"))
        lay_scale = QVBoxLayout(self.group_scale)
        
        self.lbl_scale_cols = QLabel(tr("prep.select_num"))
        lay_scale.addWidget(self.lbl_scale_cols)
        self.list_scale_cols = MultiSelectComboBox()
        self.list_scale_cols.setToolTip("Select numeric columns to scale or standardize.")
        lay_scale.addWidget(self.list_scale_cols)
        
        form_scale = QFormLayout()
        self.combo_scale_method = QComboBox()
        populate_translated_combo(self.combo_scale_method, [
            ("MinMax", "prep.scl.MinMax"), ("Standard", "prep.scl.Standard"),
        ])
        self.combo_scale_method.setToolTip("Scaling method:\n• MinMax: Linearly rescales features to [0, 1].\n• Standard: Zero-mean, unit-variance standardization.")
        self.lbl_scale_method = QLabel(tr("prep.method"))
        form_scale.addRow(self.lbl_scale_method, self.combo_scale_method)
        lay_scale.addLayout(form_scale)
        
        self.btn_scale = QPushButton(tr("prep.apply_scale"))
        self.btn_scale.setToolTip("Applies the scaling transformation to the selected columns.")
        self.btn_scale.clicked.connect(self.on_scale_clicked)
        lay_scale.addWidget(self.btn_scale)
        self.layout.addWidget(self.group_scale)
        
        # --- Outliers ---
        self.group_outliers = QGroupBox(tr("prep.group_outliers"))
        lay_outliers = QVBoxLayout(self.group_outliers)
        
        self.btn_auto_outlier = QPushButton(tr("prep.auto_detect"))
        self.btn_auto_outlier.setToolTip("Automatically identifies anomalous rows using the Isolation Forest algorithm (5% contamination rate).")
        self.btn_auto_outlier.clicked.connect(self.auto_outlier_requested.emit)
        lay_outliers.addWidget(self.btn_auto_outlier)
        
        self._selected_outlier_count = 0
        self.lbl_selected_outliers = QLabel(tr("prep.selected_count", n=0))
        lay_outliers.addWidget(self.lbl_selected_outliers)
        
        self.btn_remove_outliers = QPushButton(tr("prep.remove_points"))
        self.btn_remove_outliers.setToolTip("Permanently drops all selected outlier rows (manual orange points and auto-detected red points) from the dataset.")
        self.btn_remove_outliers.setStyleSheet("background-color: #e74c3c; color: white;")
        self.btn_remove_outliers.clicked.connect(self.remove_outliers_requested.emit)
        lay_outliers.addWidget(self.btn_remove_outliers)
        
        self.btn_clear_outliers = QPushButton(tr("prep.clear_outliers"))
        self.btn_clear_outliers.setToolTip("Clears all outlier selections from the plot without modifying the dataset.")
        self.btn_clear_outliers.clicked.connect(self.clear_outliers_requested.emit)
        lay_outliers.addWidget(self.btn_clear_outliers)
        
        self.layout.addWidget(self.group_outliers)
        self.layout.addStretch()

    def retranslate_ui(self):
        self.btn_return.setText(tr("prep.return"))
        self.group_impute.setTitle(tr("prep.group_impute"))
        self.lbl_impute_cols.setText(tr("prep.select_num"))
        self.lbl_impute_method.setText(tr("prep.method"))
        populate_translated_combo(self.combo_impute_method, [
            ("Mean", "prep.imp.Mean"), ("Median", "prep.imp.Median"),
            ("Mode", "prep.imp.Mode"), ("KNN", "prep.imp.KNN"),
        ])
        self.btn_impute.setText(tr("prep.apply_impute"))
        self.group_scale.setTitle(tr("prep.group_scale"))
        self.lbl_scale_cols.setText(tr("prep.select_num"))
        self.lbl_scale_method.setText(tr("prep.method"))
        populate_translated_combo(self.combo_scale_method, [
            ("MinMax", "prep.scl.MinMax"), ("Standard", "prep.scl.Standard"),
        ])
        self.btn_scale.setText(tr("prep.apply_scale"))
        self.group_outliers.setTitle(tr("prep.group_outliers"))
        self.btn_auto_outlier.setText(tr("prep.auto_detect"))
        self.lbl_selected_outliers.setText(tr("prep.selected_count", n=self._selected_outlier_count))
        self.btn_remove_outliers.setText(tr("prep.remove_points"))
        self.btn_clear_outliers.setText(tr("prep.clear_outliers"))
        
    def update_columns(self):
        """Update column lists from DataManager."""
        self.list_impute_cols.clear()
        self.list_scale_cols.clear()
        
        if self.data_manager.df is not None:
            num_cols = self.data_manager.get_numeric_columns()
            self.list_impute_cols.addItems(num_cols)
            self.list_scale_cols.addItems(num_cols)
            
    def on_impute_clicked(self):
        selected = [item.text() for item in self.list_impute_cols.selectedItems()]
        if not selected:
            QMessageBox.warning(self, tr("common.warning"), tr("prep.select_one"))
            return
        method = combo_value(self.combo_impute_method)
        self.impute_requested.emit(selected, method)
        
    def on_scale_clicked(self):
        selected = [item.text() for item in self.list_scale_cols.selectedItems()]
        if not selected:
            QMessageBox.warning(self, tr("common.warning"), tr("prep.select_one"))
            return
        method = combo_value(self.combo_scale_method)
        self.scale_requested.emit(selected, method)
        
    def update_selection_count(self, selection):
        count = len(selection) if isinstance(selection, list) else selection
        self._selected_outlier_count = count
        self.lbl_selected_outliers.setText(tr("prep.selected_count", n=count))

