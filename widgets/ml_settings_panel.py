from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QComboBox, QLabel, 
                             QSpinBox, QPushButton, QDoubleSpinBox, QProgressBar, QHBoxLayout,
                             QListWidget, QAbstractItemView)
from PyQt6.QtCore import pyqtSignal
from utils.i18n import tr, populate_translated_combo

class MLSettingsPanel(QWidget):
    # We will emit signals that main_window catches to call the correct function on the active MachineLearningWidget
    train_requested = pyqtSignal()
    predict_requested = pyqtSignal()
    autotune_requested = pyqtSignal()
    importance_requested = pyqtSignal()
    save_requested = pyqtSignal()
    load_requested = pyqtSignal()
    download_requested = pyqtSignal()
    return_requested = pyqtSignal()
    update_plot_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        
        self.combo_task = QComboBox()
        populate_translated_combo(self.combo_task, [
            ("Classification", "ml.task.Classification"),
            ("Regression", "ml.task.Regression"),
        ])
        self.combo_task.setToolTip("Supervised task type: Classification (discrete classes) or Regression (continuous numerical values).")
        
        # Changed from QComboBox to QListWidget for multi-output support
        self.list_target = QListWidget()
        self.list_target.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.list_target.setMaximumHeight(80)
        self.list_target.setToolTip("Target variable(s) (Y). Select 1 target for Single-Output, or hold Ctrl/Shift to select multiple targets (Multi-Output).")
        
        self.spin_k = QSpinBox()
        self.spin_k.setRange(2, 50)
        self.spin_k.setValue(3)
        self.spin_k.setToolTip("Number of nearest neighbors (KNN) or number of clusters (K-Means).\nRecommended range: 3 to 15 (default: 3).")
        self.lbl_k = QLabel(tr("ml.k"))
        
        self.spin_trees = QSpinBox()
        self.spin_trees.setRange(10, 1000)
        self.spin_trees.setValue(100)
        self.spin_trees.setToolTip("Number of trees in the ensemble (n_estimators) for Random Forest or XGBoost.\nHigher values improve accuracy and stability at the cost of training time.\nRecommended range: 50 to 300 (default: 100).")
        self.lbl_trees = QLabel(tr("ml.trees"))
        
        self.spin_depth = QSpinBox()
        self.spin_depth.setRange(1, 100)
        self.spin_depth.setValue(6)
        self.spin_depth.setToolTip("Maximum depth of each decision tree (max_depth).\nControls model complexity and prevents overfitting.\nRecommended range: 3 to 10 (default: 6).")
        self.lbl_depth = QLabel(tr("ml.depth"))
        
        self.spin_lr = QDoubleSpinBox()
        self.spin_lr.setRange(0.001, 1.0)
        self.spin_lr.setSingleStep(0.05)
        self.spin_lr.setValue(0.1)
        self.spin_lr.setToolTip("Learning rate for XGBoost (eta).\nControls the shrinkage step at each boosting iteration.\nRecommended range: 0.01 to 0.2 (default: 0.1).")
        self.lbl_lr = QLabel(tr("ml.lr"))
        
        self.btn_train = QPushButton(tr("ml.train"))
        self.btn_train.setToolTip("Trains the selected model using configured input features and target variables.")
        self.btn_train.clicked.connect(self.train_requested.emit)
        
        self.btn_predict = QPushButton(tr("ml.predict"))
        self.btn_predict.setToolTip("Generates predictions on new data using the currently trained or loaded model.")
        self.btn_predict.clicked.connect(self.predict_requested.emit)
        
        self.btn_autotune = QPushButton(tr("ml.autotune"))
        self.btn_autotune.setToolTip("Automatic hyperparameter optimization via RandomizedSearchCV with 3-fold cross-validation.\nExplores candidate combinations and applies the best parameters.")
        self.btn_autotune.clicked.connect(self.autotune_requested.emit)
        
        self.btn_importance = QPushButton(tr("ml.importance"))
        self.btn_importance.setToolTip("Displays the relative importance of each feature in decision making (Random Forest & XGBoost).")
        self.btn_importance.clicked.connect(self.importance_requested.emit)
        
        self.btn_save = QPushButton(tr("ml.save"))
        self.btn_save.setToolTip("Saves the trained model, feature names, and metadata to a serialized file (.pkl).")
        self.btn_save.clicked.connect(self.save_requested.emit)
        
        self.btn_load = QPushButton(tr("ml.load"))
        self.btn_load.setToolTip("Loads a previously saved model (.pkl) for immediate inference.")
        self.btn_load.clicked.connect(self.load_requested.emit)
        
        self.btn_download = QPushButton(tr("ml.download"))
        self.btn_download.setToolTip("Exports a comprehensive Excel (.xlsx) report containing Predictions, Metrics, and Settings sheets.")
        self.btn_download.clicked.connect(self.download_requested.emit)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.hide()
        
        # Layouts
        self.btn_return = QPushButton(tr("ml.return"))
        self.btn_return.setToolTip("Returns to the primary data exploration and plotting view.")
        self.btn_return.setStyleSheet("background-color: #2c3e50; color: white; font-weight: bold;")
        self.btn_return.clicked.connect(self.return_requested.emit)
        self.layout.addWidget(self.btn_return)
        self.layout.addSpacing(10)
        
        self.btn_update = QPushButton(tr("ml.update_plot"))
        self.btn_update.setToolTip("Updates or renders data visualization in the active Machine Learning tab.")
        self.btn_update.setStyleSheet("background-color: #3498db; color: white; font-weight: bold;")
        self.btn_update.clicked.connect(self.update_plot_requested.emit)
        self.layout.addWidget(self.btn_update)
        
        self.w_task = QWidget()
        l_task = QHBoxLayout(self.w_task)
        l_task.setContentsMargins(0,0,0,0)
        self.lbl_task = QLabel(tr("ml.task"))
        l_task.addWidget(self.lbl_task)
        l_task.addWidget(self.combo_task)
        self.layout.addWidget(self.w_task)
        
        self.w_target = QWidget()
        l_target = QVBoxLayout(self.w_target)
        l_target.setContentsMargins(0,0,0,0)
        self.lbl_target = QLabel(tr("ml.targets"))
        l_target.addWidget(self.lbl_target)
        l_target.addWidget(self.list_target)
        self.layout.addWidget(self.w_target)
        
        self.layout.addSpacing(15)
        self.layout.addWidget(self.lbl_k)
        self.layout.addWidget(self.spin_k)
        self.layout.addWidget(self.lbl_trees)
        self.layout.addWidget(self.spin_trees)
        self.layout.addWidget(self.lbl_depth)
        self.layout.addWidget(self.spin_depth)
        self.layout.addWidget(self.lbl_lr)
        self.layout.addWidget(self.spin_lr)
        
        self.layout.addSpacing(15)
        self.layout.addWidget(self.progress_bar)
        self.layout.addWidget(self.btn_train)
        self.layout.addWidget(self.btn_autotune)
        self.layout.addWidget(self.btn_predict)
        self.layout.addWidget(self.btn_importance)
        self.layout.addWidget(self.btn_save)
        self.layout.addWidget(self.btn_load)
        self.layout.addWidget(self.btn_download)
        
        self.layout.addStretch()

    def retranslate_ui(self):
        populate_translated_combo(self.combo_task, [
            ("Classification", "ml.task.Classification"),
            ("Regression", "ml.task.Regression"),
        ])
        self.lbl_k.setText(tr("ml.k"))
        self.lbl_trees.setText(tr("ml.trees"))
        self.lbl_depth.setText(tr("ml.depth"))
        self.lbl_lr.setText(tr("ml.lr"))
        self.btn_train.setText(tr("ml.train"))
        self.btn_predict.setText(tr("ml.predict"))
        self.btn_autotune.setText(tr("ml.autotune"))
        self.btn_importance.setText(tr("ml.importance"))
        self.btn_save.setText(tr("ml.save"))
        self.btn_load.setText(tr("ml.load"))
        self.btn_download.setText(tr("ml.download"))
        self.btn_return.setText(tr("ml.return"))
        self.btn_update.setText(tr("ml.update_plot"))
        self.lbl_task.setText(tr("ml.task"))
        self.lbl_target.setText(tr("ml.targets"))
        
    def set_technique(self, tech):
        is_unsup = tech in ["PCA", "K-Means"]
        
        self.w_task.setVisible(not is_unsup)
        self.w_target.setVisible(not is_unsup)
        self.btn_train.setVisible(not is_unsup)
        self.btn_autotune.setVisible(not is_unsup)
        self.btn_predict.setVisible(not is_unsup)
        self.btn_save.setVisible(not is_unsup)
        self.btn_load.setVisible(not is_unsup)
        
        self.lbl_k.setVisible(tech in ["K-Means", "K-Nearest Neighbors"])
        self.spin_k.setVisible(tech in ["K-Means", "K-Nearest Neighbors"])
        self.lbl_trees.setVisible(tech in ["Random Forest", "XGBoost"])
        self.spin_trees.setVisible(tech in ["Random Forest", "XGBoost"])
        self.lbl_depth.setVisible(tech in ["Random Forest", "XGBoost"])
        self.spin_depth.setVisible(tech in ["Random Forest", "XGBoost"])
        self.lbl_lr.setVisible(tech == "XGBoost")
        self.spin_lr.setVisible(tech == "XGBoost")
        self.btn_importance.setVisible(tech in ["Random Forest", "XGBoost"])
        self.btn_update.setVisible(tech in ["PCA", "K-Means"])

    def get_selected_targets(self):
        return [item.text() for item in self.list_target.selectedItems()]

    def set_selected_targets(self, targets):
        self.list_target.clearSelection()
        if not isinstance(targets, list):
            targets = [targets]
        for i in range(self.list_target.count()):
            item = self.list_target.item(i)
            if item.text() in targets:
                item.setSelected(True)

    def populate_target(self, df):
        if df is None: return
        current_targets = self.get_selected_targets()
        self.list_target.blockSignals(True)
        self.list_target.clear()
        self.list_target.addItems(df.columns.tolist())
        self.set_selected_targets(current_targets)
        self.list_target.blockSignals(False)
