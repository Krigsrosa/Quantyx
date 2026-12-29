from PyQt6.QtWidgets import (QMainWindow, QDockWidget, QFileDialog, QMessageBox, 
                             QListWidget, QVBoxLayout, QHBoxLayout, QWidget, QComboBox, QLabel, QTabWidget,
                             QListWidgetItem, QProgressBar, QPushButton, QLineEdit)
from PyQt6.QtCore import Qt, QCoreApplication, QByteArray, QBuffer, QIODevice, QTimer
from PyQt6.QtGui import QPixmap, QIcon
import joblib
import os
from data.data_manager import DataManager
from widgets.data_table_view import DataTableView
from plots.fast_plots import ScatterPlotWidget
from plots.stat_plots import HistogramWidget, BoxPlotWidget, CorrelationMatrixWidget, BarPlotWidget, LinePlotWidget
from plots.quality_plots import ControlChartWidget, ProbabilityPlotWidget
from plots.facet_container import FacetContainer
from plots.ml_plots import MachineLearningWidget
from plots.parallel_plots import ParallelPlotWidget
from plots.style import ConfigStore, KIND_BY_TAB, StyleHistory
from widgets.filter_panel import FilterPanel
from widgets.properties_panel import PropertiesPanel
from widgets.report_panel import ReportPanel
from ui.help_dialog import HelpDialog
from utils.i18n import LanguageManager, SUPPORTED_LANGUAGES, tr, combo_value, set_combo_by_value
from utils.logger import logger

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        from PyQt6.QtCore import QThreadPool
        self.threadpool = QThreadPool()
        
        self.setWindowTitle("Quantyx - Data Analysis & ML")
        self.resize(1200, 800)
        
        self.data_manager = DataManager()
        self.data_manager.data_loaded.connect(self.on_data_loaded)
        self.data_manager.error_occurred.connect(self.on_data_error)
        
        self.plot_properties = {
            'point_size': 5,
            'show_grid_x': True,
            'show_grid_y': True,
            'palette': 'viridis'
        }
        
        # Plot style (PlotConfig per plot kind), undo/redo history and debounced property updates
        self.config_store = ConfigStore()
        self.style_history = StyleHistory()
        self._active_kind = 'scatter'
        self.style_history.record(self._active_kind, self.config_store.get(self._active_kind))
        self._pending_props = None
        self._props_timer = QTimer(self)
        self._props_timer.setSingleShot(True)
        self._props_timer.setInterval(120)
        self._props_timer.timeout.connect(self._flush_properties)
        
        self.setup_ui()
        self.setup_menus()
        LanguageManager.signals().language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.hide()
        self.statusBar().addPermanentWidget(self.progress_bar)
        
        # Iniciar verificação de nova versão em background
        self.check_updates_async()
        
    def setup_ui(self):
        # Central widget is now a Tab Widget
        self.tab_widget = QTabWidget()
        
        self.plot_scatter = ScatterPlotWidget()
        self.plot_histogram = HistogramWidget()
        self.plot_boxplot = BoxPlotWidget()
        self.plot_barplot = BarPlotWidget()
        self.plot_lineplot = LinePlotWidget()
        self.plot_parallel = ParallelPlotWidget()
        self.plot_corr = CorrelationMatrixWidget()
        self.plot_imr = ControlChartWidget()
        self.plot_probplot = ProbabilityPlotWidget()
        from plots.other_plots import PiePlotWidget, RadarPlotWidget
        self.plot_pie = PiePlotWidget()
        self.plot_radar = RadarPlotWidget()
        from ui.pivot_table_widget import PivotTableWidget
        self.pivot_table_widget = PivotTableWidget(self.data_manager)
        self.pivot_table_widget.send_to_plots_requested.connect(self.on_pivot_send_to_plots)
        self.pivot_table_widget.restore_original_requested.connect(self.on_restore_original_dataset)
        self.pivot_table_widget.return_to_plots_requested.connect(self.return_to_plots)
        
        self.facet_scatter = FacetContainer(self.plot_scatter, ScatterPlotWidget)
        self.facet_histogram = FacetContainer(self.plot_histogram, HistogramWidget)
        self.facet_boxplot = FacetContainer(self.plot_boxplot, BoxPlotWidget)
        self.facet_barplot = FacetContainer(self.plot_barplot, BarPlotWidget)
        self.facet_lineplot = FacetContainer(self.plot_lineplot, LinePlotWidget)
        
        for pw in (self.plot_scatter, self.plot_histogram, self.plot_boxplot, self.plot_barplot,
                   self.plot_lineplot, self.plot_imr, self.plot_probplot, self.plot_pie, self.plot_radar):
            pw.element_activated.connect(self.on_plot_element_activated)
        self.plot_scatter.point_clicked.connect(self.on_plot_point_clicked)
        
        self.tab_widget.addTab(self.facet_scatter, "Scatter")
        self.tab_widget.addTab(self.facet_histogram, "Histogram")
        self.tab_widget.addTab(self.facet_boxplot, "Boxplot")
        self.tab_widget.addTab(self.facet_barplot, "Bar Plot")
        self.tab_widget.addTab(self.facet_lineplot, "Line Plot")
        self.tab_widget.addTab(self.plot_parallel, "Parallel Coordinates")
        self.tab_widget.addTab(self.plot_corr, "Correlation Matrix")
        self.tab_widget.addTab(self.plot_imr, "Control Chart (I-MR)")
        self.tab_widget.addTab(self.plot_probplot, "Probability Plot")
        self.tab_widget.addTab(self.plot_pie, "Pie / Donut")
        self.tab_widget.addTab(self.plot_radar, "Radar")
        
        from widgets.ml_settings_panel import MLSettingsPanel
        
        self.ml_settings_panel = MLSettingsPanel()
        self.ml_tab_widget = QTabWidget()
        
        # Create ML Widgets for each technique
        self.ml_widgets = {}
        techniques = ["PCA", "K-Means", "K-Nearest Neighbors", "Random Forest", "XGBoost"]
        for tech in techniques:
            w = MachineLearningWidget(self.ml_settings_panel, tech)
            w.model_loaded.connect(self.on_ml_model_loaded)
            self.ml_tab_widget.addTab(w, tech)
            self.ml_widgets[tech] = w
            
        self.ml_tab_widget.currentChanged.connect(self.on_ml_tab_changed)
        
        # Connect panel signals to active ML widget
        self.ml_settings_panel.update_plot_requested.connect(self.update_plot)
        self.ml_settings_panel.train_requested.connect(self.on_ml_train_requested)
        self.ml_settings_panel.predict_requested.connect(self.on_ml_predict_requested)
        self.ml_settings_panel.autotune_requested.connect(self.on_ml_autotune_requested)
        self.ml_settings_panel.importance_requested.connect(self.on_ml_importance_requested)
        self.ml_settings_panel.save_requested.connect(lambda: self.get_active_ml_widget().save_model())
        self.ml_settings_panel.load_requested.connect(lambda: self.get_active_ml_widget().load_model())
        self.ml_settings_panel.download_requested.connect(lambda: self.get_active_ml_widget().download_results())
        self.ml_settings_panel.return_requested.connect(self.return_to_plots)
        
        self.report_panel = ReportPanel()
        self.tab_widget.currentChanged.connect(self.on_tab_changed)
        
        from PyQt6.QtWidgets import QStackedWidget
        self.central_stack = QStackedWidget()
        self.setCentralWidget(self.central_stack)
        
        self.central_stack.addWidget(self.tab_widget)
        
        from plots.outlier_plot import OutlierPlotWidget
        self.outlier_plot = OutlierPlotWidget()
        self.central_stack.addWidget(self.outlier_plot)
        self.central_stack.addWidget(self.ml_tab_widget)
        from widgets.optimization_settings_panel import OptimizationSettingsPanel
        from plots.optimization_plots import OptimizationHubWidget
        self.opt_settings_panel = OptimizationSettingsPanel()
        self.opt_settings_panel.return_requested.connect(self.return_to_plots)
        self.optimization_widget = OptimizationHubWidget(self.opt_settings_panel)
        self.optimization_widget.status_message.connect(lambda msg: self.statusBar().showMessage(msg, 5000))
        self.central_stack.addWidget(self.optimization_widget)

        from ui.home_page import HomePageWidget
        self.home_page = HomePageWidget()
        self.home_page.hub_selected.connect(self.on_home_hub_selected)
        self.home_page.load_data_requested.connect(self.open_file_dialog)
        self.home_page.sql_requested.connect(self.open_sql_dialog)
        self.home_page.open_project_requested.connect(self.load_project)
        self.central_stack.addWidget(self.home_page)
        self.central_stack.addWidget(self.pivot_table_widget)
        self._pending_hub = None

        from PyQt6.QtWidgets import QToolBar
        from PyQt6.QtGui import QAction
        self.toolbar = QToolBar("Main Toolbar")
        self.addToolBar(self.toolbar)
        self.action_home = QAction("🏠 Home", self)
        self.action_home.setToolTip("Return to the Welcome / Home Page.")
        self.action_home.triggered.connect(self.show_home_page)
        self.toolbar.addAction(self.action_home)
        self.toolbar.addSeparator()

        self.action_add_to_report = QAction("📸 Add Current Plot to Presentation", self)
        self.action_add_to_report.setToolTip("Captures current high-resolution plot for the PowerPoint Presentation Gallery.")
        self.action_add_to_report.triggered.connect(self.add_plot_to_report)
        self.toolbar.addAction(self.action_add_to_report)
        self.toolbar.addSeparator()

        self.action_crosshair = QAction("✛ Crosshair", self)
        self.action_crosshair.setCheckable(True)
        self.action_crosshair.setToolTip("Toggles interactive crosshair and coordinate/point tooltip.")
        self.action_crosshair.toggled.connect(self.toggle_crosshair)
        self.toolbar.addAction(self.action_crosshair)

        self.action_reset_view = QAction("↺ Reset View", self)
        self.action_reset_view.setToolTip("Resets zoom and pan of the active plot.")
        self.action_reset_view.triggered.connect(self.reset_current_view)
        self.toolbar.addAction(self.action_reset_view)

        self.toolbar.addSeparator()
        self.action_undo_style = QAction("↶ Undo Style", self)
        self.action_undo_style.setShortcut("Ctrl+Z")
        self.action_undo_style.setToolTip("Undoes the last plot style change (Ctrl+Z).")
        self.action_undo_style.triggered.connect(self.undo_style)
        self.toolbar.addAction(self.action_undo_style)

        self.action_redo_style = QAction("↷ Redo Style", self)
        self.action_redo_style.setShortcut("Ctrl+Y")
        self.action_redo_style.setToolTip("Redoes a reverted plot style change (Ctrl+Y).")
        self.action_redo_style.triggered.connect(self.redo_style)
        self.toolbar.addAction(self.action_redo_style)
        
        # Setup Docks
        self.setup_docks()
        self.show_home_page()
        
    def setup_docks(self):
        # 1. Variable List Dock (Left)
        self.var_dock = QDockWidget("Variables", self)
        self.var_dock.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        
        var_widget = QWidget()
        var_layout = QVBoxLayout(var_widget)
        
        from PyQt6.QtWidgets import QAbstractItemView
        self.var_list = QListWidget()
        self.var_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        
        # Text removed as per request
        var_layout.addWidget(self.var_list)
        
        self.lbl_x_axis = QLabel("X Axis:")
        var_layout.addWidget(self.lbl_x_axis)
        self.combo_x = QComboBox()
        self.combo_x.setToolTip("Select numerical or temporal variable for the horizontal axis (X).")
        var_layout.addWidget(self.combo_x)
        
        self.lbl_y_axis = QLabel("Y Axis:")
        var_layout.addWidget(self.lbl_y_axis)
        self.combo_y = QComboBox()
        self.combo_y.setToolTip("Select numerical variable for the vertical axis (Y).")
        var_layout.addWidget(self.combo_y)
        
        self.lbl_y2 = QLabel("Y2 Axis (Secondary):")
        var_layout.addWidget(self.lbl_y2)
        self.combo_y2 = QComboBox()
        self.combo_y2.addItem(tr("common.none"), "None")
        self.combo_y2.setToolTip("Optional secondary vertical axis variable (Scatter and Line plots).")
        var_layout.addWidget(self.combo_y2)
        
        self.lbl_color_by = QLabel("Color by:")
        var_layout.addWidget(self.lbl_color_by)
        self.combo_color = QComboBox()
        self.combo_color.setToolTip("Select categorical column for discrete color mapping with legend.")
        var_layout.addWidget(self.combo_color)
        
        self.edit_color_rule = QLineEdit()
        self.edit_color_rule.setPlaceholderText("Rule e.g. TS > 1000")
        self.edit_color_rule.setToolTip("Logical Boolean rule to highlight data points without altering the dataset (e.g. TS > 1000 or Temp > 80 & Pres < 50).")
        var_layout.addWidget(self.edit_color_rule)
        
        self.lbl_panel_by = QLabel("Panel by (Facets):")
        var_layout.addWidget(self.lbl_panel_by)
        self.combo_panel = QComboBox()
        self.combo_panel.addItem(tr("common.none"), "None")
        self.combo_panel.setToolTip("Splits the plot into a grid of small multiples, one per category (Minitab Panel by / Tableau Facets).")
        var_layout.addWidget(self.combo_panel)
        
        btn_var_row = QHBoxLayout()
        btn_var_row.setContentsMargins(0, 0, 0, 0)
        btn_var_row.setSpacing(4)
        self.btn_update_plot = QPushButton("Update Plot")
        self.btn_update_plot.setToolTip("Renders or refreshes the active plot with selected variables (prevents UI freeze on large datasets).")
        self.btn_update_plot.clicked.connect(self.update_plot)
        self.btn_update_plot.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 5px;")
        btn_var_row.addWidget(self.btn_update_plot, stretch=1)

        self.btn_calc_col = QPushButton("fx")
        self.btn_calc_col.setFixedWidth(36)
        self.btn_calc_col.setToolTip(tr("calc.btn.tip"))
        self.btn_calc_col.setStyleSheet("background-color: #8e44ad; color: white; font-weight: bold; padding: 5px;")
        self.btn_calc_col.clicked.connect(self.open_calculated_columns)
        btn_var_row.addWidget(self.btn_calc_col)
        var_layout.addLayout(btn_var_row)

        self.btn_restore_dataset = QPushButton(tr("pivot.restore"))
        self.btn_restore_dataset.setStyleSheet("background-color: #e67e22; color: white; font-weight: bold; padding: 5px;")
        self.btn_restore_dataset.clicked.connect(self.on_restore_original_dataset)
        self.btn_restore_dataset.hide()
        var_layout.addWidget(self.btn_restore_dataset)
        
        self.var_dock.setWidget(var_widget)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.var_dock)
        
        # 2. Data Table Dock (Bottom)
        self.data_dock = QDockWidget("Data View", self)
        self.data_dock.setTitleBarWidget(QWidget())
        self.data_table = DataTableView()
        self.data_table.round_column_requested.connect(self.on_round_column_requested)
        self.data_table.restore_column_requested.connect(self.on_restore_column_requested)
        self.data_dock.setWidget(self.data_table)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.data_dock)
        
        # 3. Filter Dock (Right)
        self.filter_dock = QDockWidget("Filters", self)
        self.filter_dock.setTitleBarWidget(QWidget())
        self.filter_panel = FilterPanel(self.data_manager)
        self.filter_dock.setWidget(self.filter_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.filter_dock)
        
        self.filter_panel.filter_applied.connect(self.on_filter_applied)
        
        # 4. Properties Dock (Right)
        self.props_dock = QDockWidget("Plot Properties", self)
        self.props_dock.setTitleBarWidget(QWidget())
        
        from PyQt6.QtWidgets import QScrollArea
        self.props_scroll = QScrollArea()
        self.props_scroll.setWidgetResizable(True)
        
        self.props_panel = PropertiesPanel()
        self.props_scroll.setWidget(self.props_panel)
        
        self.props_dock.setWidget(self.props_scroll)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.props_dock)
        
        self.props_panel.properties_changed.connect(self.on_properties_changed)
        
        # 4.5 Gallery Dock (Right)
        self.gallery_dock = QDockWidget("Gallery", self)
        self.gallery_dock.setTitleBarWidget(QWidget())
        self.gallery_dock.setWidget(self.report_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.gallery_dock)
        
        # Tabify Filter, Properties, and Gallery
        self.tabifyDockWidget(self.filter_dock, self.props_dock)
        self.tabifyDockWidget(self.props_dock, self.gallery_dock)
        
        # 4.5. ML Settings Dock (Right, hidden by default, tabified between Props and Gallery)
        self.ml_dock = QDockWidget("ML Settings", self)
        self.ml_dock.setTitleBarWidget(QWidget())
        
        ml_scroll = QScrollArea()
        ml_scroll.setWidgetResizable(True)
        ml_scroll.setWidget(self.ml_settings_panel)
        self.ml_dock.setWidget(ml_scroll)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.ml_dock)
        self.tabifyDockWidget(self.props_dock, self.ml_dock)
        self.tabifyDockWidget(self.ml_dock, self.gallery_dock)
        self.ml_dock.hide()

        # 4.6. Optimization Settings Dock (Right, hidden by default)
        self.opt_dock = QDockWidget("Optimization Settings", self)
        self.opt_dock.setTitleBarWidget(QWidget())
        opt_scroll = QScrollArea()
        opt_scroll.setWidgetResizable(True)
        opt_scroll.setWidget(self.opt_settings_panel)
        self.opt_dock.setWidget(opt_scroll)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.opt_dock)
        self.tabifyDockWidget(self.ml_dock, self.opt_dock)
        self.tabifyDockWidget(self.opt_dock, self.gallery_dock)
        self.opt_dock.hide()
        self.ml_dock.hide()
        
        self.props_dock.raise_()
        
        # 5. Preprocessing Dock (Right, hidden by default)
        self.prep_dock = QDockWidget("Preprocessing Settings", self)
        self.prep_dock.setTitleBarWidget(QWidget())
        from ui.preprocessing_panel import PreprocessingPanel
        self.prep_panel = PreprocessingPanel(self.data_manager)
        
        prep_scroll = QScrollArea()
        prep_scroll.setWidgetResizable(True)
        prep_scroll.setWidget(self.prep_panel)
        
        self.prep_dock.setWidget(prep_scroll)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.prep_dock)
        self.prep_dock.hide()
        
        # Connect prep signals
        self.prep_panel.impute_requested.connect(self.on_impute_requested)
        self.prep_panel.scale_requested.connect(self.on_scale_requested)
        self.prep_panel.auto_outlier_requested.connect(self.on_auto_outlier_requested)
        self.prep_panel.remove_outliers_requested.connect(self.on_remove_outliers_requested)
        self.prep_panel.clear_outliers_requested.connect(self.on_clear_outliers_requested)
        
        # Connect outlier plot signals
        self.outlier_plot.selection_changed.connect(self.prep_panel.update_selection_count)
        self.prep_panel.return_to_plots_requested.connect(self.return_to_plots)
        
    def setup_menus(self):
        from PyQt6.QtGui import QActionGroup
        menubar = self.menuBar()
        self.file_menu = menubar.addMenu(tr("menu.file"))
        
        self.open_action = self.file_menu.addAction(tr("menu.file.open"))
        self.open_action.triggered.connect(self.open_file_dialog)
        self.open_action.setShortcut("Ctrl+O")
        
        self.save_proj_action = self.file_menu.addAction(tr("menu.file.save_project"))
        self.save_proj_action.triggered.connect(self.save_project)
        self.save_proj_action.setShortcut("Ctrl+S")
        
        self.load_proj_action = self.file_menu.addAction(tr("menu.file.load_project"))
        self.load_proj_action.triggered.connect(self.load_project)
        
        self.file_menu.addSeparator()
        
        self.export_data_act = self.file_menu.addAction(tr("menu.file.export_data"))
        self.export_data_act.triggered.connect(self.export_data_xlsx)
        
        self.export_plot_png_act = self.file_menu.addAction(tr("menu.file.export_png"))
        self.export_plot_png_act.triggered.connect(self.export_plot_png)
        
        self.export_plot_pdf_act = self.file_menu.addAction(tr("menu.file.export_pdf"))
        self.export_plot_pdf_act.triggered.connect(self.export_plot_pdf)
        
        self.export_pub_act = self.file_menu.addAction(tr("menu.file.export_pub"))
        self.export_pub_act.triggered.connect(self.export_plot_publication)
        
        self.copy_plot_act = self.file_menu.addAction(tr("menu.file.copy_clipboard"))
        self.copy_plot_act.setShortcut("Ctrl+Shift+C")
        self.copy_plot_act.triggered.connect(self.copy_plot_to_clipboard)
        
        self.file_menu.addSeparator()
        self.exit_action = self.file_menu.addAction(tr("menu.file.exit"))
        self.exit_action.triggered.connect(self.close)
        
        self.help_menu = menubar.addMenu(tr("menu.help"))
        self.doc_action = self.help_menu.addAction(tr("menu.help.docs"))
        self.doc_action.triggered.connect(self.show_help_dialog)
        
        self.help_menu.addSeparator()
        
        self.contact_action = self.help_menu.addAction(tr("menu.help.contact"))
        self.contact_action.triggered.connect(self.contact_developer)
        
        self.settings_menu = menubar.addMenu(tr("menu.settings"))
        
        self.template_action = self.settings_menu.addAction(tr("menu.settings.templates"))
        self.template_action.triggered.connect(self.open_template_center)
        
        self.theme_action = self.settings_menu.addAction(tr("menu.settings.theme"))
        self.theme_action.triggered.connect(self.toggle_theme)

        self.language_menu = self.settings_menu.addMenu(tr("menu.settings.language"))
        self._lang_group = QActionGroup(self)
        self._lang_group.setExclusive(True)
        self._lang_actions = {}
        curr_lang = LanguageManager.current_language()
        for code, label in SUPPORTED_LANGUAGES:
            act = self.language_menu.addAction(label)
            act.setCheckable(True)
            act.setChecked(code == curr_lang)
            act.triggered.connect(lambda _checked=False, c=code: LanguageManager.set_language(c))
            self._lang_group.addAction(act)
            self._lang_actions[code] = act
        
        self.sql_menu = menubar.addMenu(tr("menu.sql"))
        self.sql_action = self.sql_menu.addAction(tr("menu.sql.databricks"))
        self.sql_action.triggered.connect(self.open_sql_dialog)
        
        self.prep_menu = menubar.addMenu(tr("menu.prep"))
        self.prep_action = self.prep_menu.addAction(tr("menu.prep.open"))
        self.prep_action.triggered.connect(self.toggle_preprocessing_mode)
        self.calc_col_action = self.prep_menu.addAction(tr("menu.prep.calc_cols"))
        self.calc_col_action.triggered.connect(self.open_calculated_columns)
        self.pivot_action = self.prep_menu.addAction(tr("menu.prep.pivot"))
        self.pivot_action.triggered.connect(self.toggle_pivot_mode)
        
        self.ml_menu = menubar.addMenu(tr("menu.ai"))
        self.ml_action = self.ml_menu.addAction(tr("menu.ai.ml"))
        self.ml_action.triggered.connect(self.toggle_ml_mode)
        self.opt_action = self.ml_menu.addAction(tr("menu.ai.opt"))
        self.opt_action.triggered.connect(self.toggle_optimization_mode)

    def retranslate_ui(self, _code=None):
        self.setWindowTitle(tr("app.title"))
        # Menus
        self.file_menu.setTitle(tr("menu.file"))
        self.open_action.setText(tr("menu.file.open"))
        self.save_proj_action.setText(tr("menu.file.save_project"))
        self.load_proj_action.setText(tr("menu.file.load_project"))
        self.export_data_act.setText(tr("menu.file.export_data"))
        self.export_plot_png_act.setText(tr("menu.file.export_png"))
        self.export_plot_pdf_act.setText(tr("menu.file.export_pdf"))
        self.export_pub_act.setText(tr("menu.file.export_pub"))
        self.copy_plot_act.setText(tr("menu.file.copy_clipboard"))
        self.exit_action.setText(tr("menu.file.exit"))
        self.help_menu.setTitle(tr("menu.help"))
        self.doc_action.setText(tr("menu.help.docs"))
        self.contact_action.setText(tr("menu.help.contact"))
        self.settings_menu.setTitle(tr("menu.settings"))
        self.template_action.setText(tr("menu.settings.templates"))
        self.theme_action.setText(tr("menu.settings.theme"))
        self.language_menu.setTitle(tr("menu.settings.language"))
        curr_lang = LanguageManager.current_language()
        for code, act in self._lang_actions.items():
            act.blockSignals(True)
            act.setChecked(code == curr_lang)
            act.blockSignals(False)
        self.sql_menu.setTitle(tr("menu.sql"))
        self.sql_action.setText(tr("menu.sql.databricks"))
        self.prep_menu.setTitle(tr("menu.prep"))
        self.prep_action.setText(tr("menu.prep.open"))
        self.calc_col_action.setText(tr("menu.prep.calc_cols"))
        self.pivot_action.setText(tr("menu.prep.pivot"))
        self.ml_menu.setTitle(tr("menu.ai"))
        self.ml_action.setText(tr("menu.ai.ml"))
        self.opt_action.setText(tr("menu.ai.opt"))

        # Toolbar
        self.toolbar.setWindowTitle(tr("toolbar.main"))
        self.action_home.setText(tr("toolbar.home"))
        self.action_home.setToolTip(tr("toolbar.home.tip"))
        self.action_add_to_report.setText(tr("toolbar.add_report"))
        self.action_add_to_report.setToolTip(tr("toolbar.add_report.tip"))
        self.action_crosshair.setText(tr("toolbar.crosshair"))
        self.action_crosshair.setToolTip(tr("toolbar.crosshair.tip"))
        self.action_reset_view.setText(tr("toolbar.reset_view"))
        self.action_reset_view.setToolTip(tr("toolbar.reset_view.tip"))
        self.action_undo_style.setText(tr("toolbar.undo_style"))
        self.action_undo_style.setToolTip(tr("toolbar.undo_style.tip"))
        self.action_redo_style.setText(tr("toolbar.redo_style"))
        self.action_redo_style.setToolTip(tr("toolbar.redo_style.tip"))

        # Tabs
        tab_keys = ("tab.scatter", "tab.histogram", "tab.boxplot", "tab.barplot", "tab.lineplot",
                    "tab.parallel", "tab.corr", "tab.imr", "tab.probplot", "tab.pie", "tab.radar")
        for idx, key in enumerate(tab_keys):
            if idx < self.tab_widget.count():
                self.tab_widget.setTabText(idx, tr(key))

        # Docks
        self.var_dock.setWindowTitle(tr("dock.variables"))
        self.data_dock.setWindowTitle(tr("dock.data_view"))
        self.filter_dock.setWindowTitle(tr("dock.filters"))
        self.props_dock.setWindowTitle(tr("dock.properties"))
        self.gallery_dock.setWindowTitle(tr("dock.gallery"))
        self.ml_dock.setWindowTitle(tr("dock.ml"))
        self.opt_dock.setWindowTitle(tr("dock.opt"))
        self.prep_dock.setWindowTitle(tr("dock.prep"))

        # Variables dock labels & tooltips
        self.lbl_x_axis.setText(tr("vars.x_axis"))
        self.combo_x.setToolTip(tr("vars.x_axis.tip"))
        self.lbl_y_axis.setText(tr("vars.y_axis"))
        self.combo_y.setToolTip(tr("vars.y_axis.tip"))
        self.lbl_y2.setText(tr("vars.y2_axis"))
        self.combo_y2.setToolTip(tr("vars.y2_axis.tip"))
        self.lbl_color_by.setText(tr("vars.color_by"))
        self.combo_color.setToolTip(tr("vars.color_by.tip"))
        self.edit_color_rule.setPlaceholderText(tr("vars.color_rule.ph"))
        self.edit_color_rule.setToolTip(tr("vars.color_rule.tip"))
        self.lbl_panel_by.setText(tr("vars.panel_by"))
        self.combo_panel.setToolTip(tr("vars.panel_by.tip"))
        self.btn_update_plot.setText(tr("vars.update_plot"))
        self.btn_update_plot.setToolTip(tr("vars.update_plot.tip"))
        self.btn_calc_col.setToolTip(tr("calc.btn.tip"))
        self.btn_restore_dataset.setText(tr("pivot.restore"))

        # Update "None" display text on variable combos while preserving userData="None"
        for cmb in (self.combo_x, self.combo_y, self.combo_y2, self.combo_color, self.combo_panel):
            for i in range(cmb.count()):
                if cmb.itemData(i) == "None" or (cmb.itemData(i) is None and cmb.itemText(i) == "None"):
                    cmb.setItemData(i, "None")
                    cmb.setItemText(i, tr("common.none"))

        # Child panels
        for child in (self.props_panel, self.filter_panel, self.report_panel, self.prep_panel,
                      self.ml_settings_panel, self.opt_settings_panel, self.pivot_table_widget, self.home_page):
            if hasattr(child, "retranslate_ui"):
                child.retranslate_ui()

        # Re-render active plot so dynamic titles/labels reflect the new language
        if self.data_manager.df is not None and _code is not None:
            self.update_plot()
        
    def on_ml_train_requested(self):
        self.update_plot()
        w = self.get_active_ml_widget()
        if w: w.train_model()
        
    def on_ml_predict_requested(self):
        self.update_plot()
        w = self.get_active_ml_widget()
        if w: w.predict_only()
        
    def on_ml_autotune_requested(self):
        self.update_plot()
        w = self.get_active_ml_widget()
        if w: w.auto_tune()
        
    def on_ml_importance_requested(self):
        self.update_plot()
        w = self.get_active_ml_widget()
        if w: w.show_feature_importance()
        
    def get_active_ml_widget(self):
        return self.ml_tab_widget.currentWidget()
        
    def on_ml_tab_changed(self):
        tech = self.ml_tab_widget.tabText(self.ml_tab_widget.currentIndex())
        self.ml_settings_panel.set_technique(tech)
        self.ml_settings_panel.populate_target(self.data_manager.filtered_df)
        
        if self.data_manager.df is not None and self.central_stack.currentIndex() == 2:
            all_cols = self.data_manager.get_column_names()
            curr_x = combo_value(self.combo_x)
            curr_y = combo_value(self.combo_y)
            
            self.combo_x.blockSignals(True)
            self.combo_y.blockSignals(True)
            self.combo_x.clear()
            self.combo_y.clear()
            self.combo_x.addItem(tr("common.none"), "None")
            self.combo_x.addItems(all_cols)
            self.combo_y.addItem(tr("common.none"), "None")
            self.combo_y.addItems(all_cols)
            
            set_combo_by_value(self.combo_x, curr_x)
            set_combo_by_value(self.combo_y, curr_y)
            
            self.combo_x.blockSignals(False)
            self.combo_y.blockSignals(False)
            
            is_pca = (tech == "PCA")
            self.lbl_color_by.setVisible(is_pca)
            self.combo_color.setVisible(is_pca)
            self.edit_color_rule.setVisible(is_pca)
        
    def toggle_ml_mode(self):
        if self.data_manager.df is None:
            QMessageBox.warning(self, tr("common.warning"), tr("msg.load_data_first"))
            return
            
        if self.central_stack.currentIndex() == 2:
            self.return_to_plots()
        else:
            self.toolbar.show()
            self.data_dock.show()
            self.central_stack.setCurrentIndex(2)
            self.prep_dock.hide()
            self.filter_dock.hide()
            self.props_dock.hide()
            self.var_dock.show()
            self.lbl_color_by.hide()
            self.combo_color.hide()
            self.lbl_y2.hide()
            self.combo_y2.hide()
            self.lbl_panel_by.hide()
            self.combo_panel.hide()
            self.edit_color_rule.hide()
            self.btn_update_plot.hide()
            self.gallery_dock.show()
            self.ml_dock.show()
            self.ml_dock.raise_()
            if hasattr(self, 'opt_dock'):
                self.opt_dock.hide()
            self.on_ml_tab_changed()
            self.update_plot()

    def toggle_optimization_mode(self):
        if self.central_stack.currentIndex() == 3:
            self.return_to_plots()
        else:
            self.toolbar.show()
            self.central_stack.setCurrentIndex(3)
            self.prep_dock.hide()
            self.filter_dock.hide()
            self.props_dock.hide()
            self.ml_dock.hide()
            self.var_dock.hide()
            self.gallery_dock.show()
            self.opt_dock.show()
            self.opt_dock.raise_()
        if False:
            
            # Force a replot so the ML widget gets the variables
            self.update_plot()
        
    def open_template_center(self):
        from ui.template_center import TemplateCenterDialog
        dlg = TemplateCenterDialog(self)
        dlg.exec()
        # Update report panel combo box if needed
        self.report_panel.load_templates()
        
    def toggle_theme(self):
        from utils.theme_manager import ThemeManager
        new_is_dark = not ThemeManager.is_dark()
        ThemeManager.set_theme(new_is_dark)
        ThemeManager.apply_to_plots(self)
        if hasattr(self, "home_page"):
            self.home_page.apply_theme(new_is_dark)
        if hasattr(self, "pivot_table_widget"):
            self.pivot_table_widget.apply_theme(new_is_dark)
        self.update_plot()

    def show_home_page(self):
        self._pending_hub = None
        self.central_stack.setCurrentWidget(self.home_page)
        self.toolbar.hide()
        for dock in (self.var_dock, self.data_dock, self.filter_dock, self.props_dock,
                     self.gallery_dock, self.ml_dock, self.opt_dock, self.prep_dock):
            dock.hide()

    def on_home_hub_selected(self, hub_id: str):
        if hub_id == "help":
            self.show_help_dialog()
            return
        if hub_id == "optimization":
            self.toggle_optimization_mode()
            return
        if hub_id == "plots":
            self.return_to_plots()
            return
        if hub_id == "pivot":
            if self.data_manager.df is None:
                self._pending_hub = "pivot"
                self.open_file_dialog()
            else:
                self.toggle_pivot_mode()
            return
        if hub_id == "ml":
            if self.data_manager.df is None:
                self._pending_hub = "ml"
                self.open_file_dialog()
            else:
                self.toggle_ml_mode()
            return
        if hub_id == "preprocessing":
            if self.data_manager.df is None:
                self._pending_hub = "preprocessing"
                self.open_file_dialog()
            else:
                self.toggle_preprocessing_mode()
            return

    def toggle_pivot_mode(self):
        if self.data_manager.df is None:
            QMessageBox.warning(self, tr("common.warning"), tr("msg.load_data_first"))
            return
        if self.central_stack.currentWidget() is self.pivot_table_widget:
            self.return_to_plots()
            return
        self.toolbar.show()
        self.central_stack.setCurrentWidget(self.pivot_table_widget)
        for dock in (self.var_dock, self.data_dock, self.props_dock, self.gallery_dock,
                     self.ml_dock, self.opt_dock, self.prep_dock):
            dock.hide()
        self.filter_dock.show()
        self.filter_dock.raise_()
        self.pivot_table_widget.update_columns()

    def toggle_preprocessing_mode(self):
        if self.data_manager.df is None:
            QMessageBox.warning(self, tr("common.warning"), tr("msg.load_data_first"))
            return
            
        self.toolbar.show()
        self.data_dock.show()
        self.central_stack.setCurrentIndex(1)
        self.var_dock.show()
        self.lbl_color_by.hide()
        self.combo_color.hide()
        self.lbl_y2.hide()
        self.combo_y2.hide()
        self.lbl_panel_by.hide()
        self.combo_panel.hide()
        self.edit_color_rule.hide()
        self.btn_update_plot.show()
        self.filter_dock.hide()
        self.props_dock.hide()
        self.gallery_dock.hide()
        self.ml_dock.hide()
        self.prep_dock.show()
        if hasattr(self, 'opt_dock'):
            self.opt_dock.hide()
        self.prep_panel.update_columns()
        
        # Override combo_x and combo_y to numeric for the outlier plot
        if self.data_manager.df is not None:
            num_cols = self.data_manager.get_numeric_columns()
            curr_x = self.combo_x.currentText()
            curr_y = self.combo_y.currentText()
            
            self.combo_x.blockSignals(True)
            self.combo_y.blockSignals(True)
            self.combo_x.clear()
            self.combo_y.clear()
            self.combo_x.addItems(num_cols)
            self.combo_y.addItems(num_cols)
            
            idx_x = self.combo_x.findText(curr_x)
            if idx_x >= 0: self.combo_x.setCurrentIndex(idx_x)
            idx_y = self.combo_y.findText(curr_y)
            if idx_y >= 0: self.combo_y.setCurrentIndex(idx_y)
            
            self.combo_x.blockSignals(False)
            self.combo_y.blockSignals(False)
        
        self.update_outlier_plot()
        
    def return_to_plots(self):
        if hasattr(self, 'opt_dock'):
            self.opt_dock.hide()
        self.toolbar.show()
        self.data_dock.show()
        self.central_stack.setCurrentIndex(0)
        self.prep_dock.hide()
        self.ml_dock.hide()
        self.var_dock.show()
        self.lbl_color_by.show()
        self.combo_color.show()
        self.edit_color_rule.show()
        self.btn_update_plot.show()
        self.filter_dock.show()
        self.props_dock.show()
        self.gallery_dock.show()
        # Force combo boxes to reset to the standard plots rules
        self.on_tab_changed(self.tab_widget.currentIndex())
        # Force a replot on the current tab
        self.update_plot()
        
    def on_impute_requested(self, cols, method):
        self.progress_bar.setRange(0, 0)
        self.progress_bar.show()
        self.statusBar().showMessage("Imputing missing data...")
        self.prep_dock.setEnabled(False)
        
        from utils.threads import Worker
        worker = Worker(self._do_impute, cols, method)
        worker.signals.result.connect(self._on_impute_success)
        worker.signals.error.connect(self._on_prep_error)
        self.threadpool.start(worker)
        
    def _do_impute(self, cols, method):
        self.data_manager.impute_missing(cols, method)
        return cols, method
        
    def _on_impute_success(self, result):
        cols, method = result
        self.data_table.set_dataframe(self.data_manager.filtered_df)
        self.update_outlier_plot()
        self.progress_bar.hide()
        self.prep_dock.setEnabled(True)
        self.statusBar().showMessage(f"Imputed {method} for columns: {', '.join(cols)}", 5000)
        QMessageBox.information(self, "Success", f"Imputed {method} for columns: {', '.join(cols)}")
        
    def _on_prep_error(self, err_tuple):
        self.progress_bar.hide()
        self.prep_dock.setEnabled(True)
        self.statusBar().showMessage("Error during preprocessing.", 5000)
        QMessageBox.critical(self, "Error", str(err_tuple[1]))
        
    def on_scale_requested(self, cols, method):
        self.progress_bar.setRange(0, 0)
        self.progress_bar.show()
        self.statusBar().showMessage("Scaling data...")
        self.prep_dock.setEnabled(False)
        
        from utils.threads import Worker
        worker = Worker(self._do_scale, cols, method)
        worker.signals.result.connect(self._on_scale_success)
        worker.signals.error.connect(self._on_prep_error)
        self.threadpool.start(worker)
        
    def _do_scale(self, cols, method):
        self.data_manager.scale_columns(cols, method)
        return cols, method
        
    def _on_scale_success(self, result):
        cols, method = result
        self.data_table.set_dataframe(self.data_manager.filtered_df)
        self.update_outlier_plot()
        self.progress_bar.hide()
        self.prep_dock.setEnabled(True)
        self.statusBar().showMessage(f"Applied {method} scaling to: {', '.join(cols)}", 5000)
        QMessageBox.information(self, "Success", f"Applied {method} scaling to: {', '.join(cols)}")
        
    def on_auto_outlier_requested(self):
        if self.data_manager.df is None and self.central_stack.currentIndex() != 3: return
        num_cols = self.data_manager.get_numeric_columns()
        if not num_cols: return
        
        # Determine which columns to use based on selection in 'All Variables'
        selected_items = self.var_list.selectedItems()
        selected_cols = [item.text() for item in selected_items]
        
        # Filter selected_cols to only include numeric ones
        valid_cols = [c for c in selected_cols if c in num_cols]
        
        # If no numeric columns were manually selected, fallback to using all numeric columns
        if not valid_cols:
            valid_cols = num_cols
            QMessageBox.information(self, "Auto Detect", "Nenhuma variável selecionada em 'All Variables'. A análise usará todas as variáveis numéricas disponíveis.")
        
        # Use isolation forest on selected numeric columns. Fill NaNs with median to avoid dropping all rows.
        df = self.data_manager.filtered_df if self.data_manager.filtered_df is not None else self.data_manager.df
        df_clean = df[valid_cols].copy()
        
        # Fill missing values with median for outlier detection purposes
        for col in valid_cols:
            df_clean[col] = df_clean[col].fillna(df_clean[col].median())
            
        df_clean = df_clean.dropna() # Drop any completely empty columns
        
        if df_clean.empty:
            QMessageBox.warning(self, "Auto Detect", "Não foi possível analisar os dados (as colunas estão vazias ou inválidas).")
            return
            
        self.progress_bar.setRange(0, 0)
        self.progress_bar.show()
        self.statusBar().showMessage("Detecting outliers...")
        self.prep_dock.setEnabled(False)
        
        from utils.threads import Worker
        worker = Worker(self._do_auto_outlier, df_clean)
        worker.signals.result.connect(self._on_auto_outlier_success)
        worker.signals.error.connect(self._on_prep_error)
        self.threadpool.start(worker)
        
    def _do_auto_outlier(self, df_clean):
        from sklearn.ensemble import IsolationForest
        iso = IsolationForest(contamination=0.05, random_state=42)
        preds = iso.fit_predict(df_clean)
        outlier_mask = preds == -1
        outlier_indices = df_clean.index[outlier_mask].tolist()
        return outlier_indices
        
    def _on_auto_outlier_success(self, outlier_indices):
        self.progress_bar.hide()
        self.prep_dock.setEnabled(True)
        self.statusBar().showMessage("Outlier detection complete.", 5000)
        self.outlier_plot.set_auto_outliers(outlier_indices)
        QMessageBox.information(self, "Auto Detect", f"Detectados {len(outlier_indices)} outliers potenciais. Verifique no gráfico.")
        
    def on_clear_outliers_requested(self):
        self.outlier_plot.clear_selections()
        
    def on_remove_outliers_requested(self):
        selected = self.outlier_plot.selected_indices
        auto = self.outlier_plot.auto_outlier_indices
        to_drop = list(selected.union(auto))
        
        if not to_drop:
            QMessageBox.information(self, "Info", "No outliers selected to remove.")
            return
            
        self.data_manager.drop_rows(to_drop)
        self.data_table.set_dataframe(self.data_manager.filtered_df)
        self.outlier_plot.clear_selections()
        self.update_outlier_plot()
        QMessageBox.information(self, "Success", f"Removed {len(to_drop)} outlier rows.")
        
    def update_outlier_plot(self):
        x_col = self.combo_x.currentText()
        y_col = self.combo_y.currentText()
        df = self.data_manager.filtered_df if self.data_manager.filtered_df is not None else self.data_manager.df
        self.outlier_plot.plot_data(df, x_col, y_col)
        
    def open_file_dialog(self):
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Open Data File", "", 
            "Data Files (*.csv *.xlsx *.parquet *.feather);;All Files (*)"
        )
        if file_name:
            self.statusBar().showMessage(tr("status.loading", file=file_name))
            self.progress_bar.setRange(0, 0) # Indeterminate spinning
            self.progress_bar.show()
            
            self.data_manager.load_data(file_name)
            
    def open_sql_dialog(self):
        from ui.sql_dialog import SQLDialog
        dialog = SQLDialog(self)
        dialog.data_fetched.connect(self.data_manager.load_dataframe)
        dialog.exec()
            
    def on_data_loaded(self, df):
        self.progress_bar.hide()
        self.statusBar().showMessage(tr("status.loaded", rows=df.shape[0], cols=df.shape[1]))
        
        # Update Table
        self.data_table.set_dataframe(df, column_rounding=self.data_manager.column_rounding)
        
        # Update Variables
        num_cols = self.data_manager.get_numeric_columns()
        
        try:
            self.var_list.itemChanged.disconnect(self.update_plot)
        except TypeError:
            pass
            
        self.var_list.clear()
        
        for col in df.columns.tolist():
            item = QListWidgetItem(col)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.var_list.addItem(item)
            
        self.combo_x.blockSignals(True)
        self.combo_y.blockSignals(True)
        self.combo_x.clear()
        self.combo_y.clear()
        
        self.combo_x.addItems(num_cols)
        self.combo_y.addItems(num_cols)
        
        self.combo_color.blockSignals(True)
        self.combo_color.clear()
        self.combo_color.addItem(tr("common.none"), "None")
        self.combo_color.addItems(df.columns.tolist())
        self.combo_color.blockSignals(False)
        
        self.combo_y2.blockSignals(True)
        self.combo_y2.clear()
        self.combo_y2.addItem(tr("common.none"), "None")
        self.combo_y2.addItems(num_cols)
        self.combo_y2.blockSignals(False)
        
        self.combo_panel.blockSignals(True)
        self.combo_panel.clear()
        self.combo_panel.addItem(tr("common.none"), "None")
        self.combo_panel.addItems(df.columns.tolist())
        self.combo_panel.blockSignals(False)
        
        if len(num_cols) > 0:
            self.combo_x.setCurrentIndex(0)
        if len(num_cols) > 1:
            self.combo_y.setCurrentIndex(1)
            
        self.combo_x.blockSignals(False)
        self.combo_y.blockSignals(False)
        
        self.filter_panel.update_columns()
        self.props_panel.set_available_columns(df.columns.tolist(), num_cols)
        self.ml_settings_panel.populate_target(df)
        self.pivot_table_widget.update_columns()
        self.btn_restore_dataset.setVisible(bool(getattr(self.data_manager, "is_pivot_active", False)))
        # Don't plot automatically on data load to avoid freezing with large datasets
        self.props_panel.update_visibility(self.tab_widget.currentIndex())

        # Route from Home Page into the requested (or default Plots) hub once data loads
        pending = self._pending_hub
        self._pending_hub = None
        if pending == "ml":
            self.toggle_ml_mode()
        elif pending == "preprocessing":
            self.toggle_preprocessing_mode()
        elif pending == "pivot":
            self.toggle_pivot_mode()
        elif self.central_stack.currentWidget() is self.home_page:
            self.return_to_plots()

    # ------------------------------------------------------------------ Calculated Columns & Pivot
    def open_calculated_columns(self):
        if self.data_manager.df is None:
            QMessageBox.warning(self, tr("common.warning"), tr("msg.load_data_first"))
            return
        from ui.calculated_column_dialog import CalculatedColumnDialog
        dlg = CalculatedColumnDialog(self.data_manager, self)
        dlg.columns_changed.connect(self._refresh_columns_after_calc)
        dlg.exec()

    def _refresh_columns_after_calc(self):
        df = self.data_manager.df
        if df is None:
            return
        num_cols = self.data_manager.get_numeric_columns()
        all_cols = df.columns.tolist()

        # Preserve current selections while refreshing combos
        curr_x = combo_value(self.combo_x)
        curr_y = combo_value(self.combo_y)
        curr_y2 = combo_value(self.combo_y2)
        curr_color = combo_value(self.combo_color)
        curr_panel = combo_value(self.combo_panel)

        self.var_list.clear()
        for col in all_cols:
            item = QListWidgetItem(col)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.var_list.addItem(item)

        self.combo_color.blockSignals(True)
        self.combo_color.clear()
        self.combo_color.addItem(tr("common.none"), "None")
        self.combo_color.addItems(all_cols)
        set_combo_by_value(self.combo_color, curr_color)
        self.combo_color.blockSignals(False)

        self.combo_panel.blockSignals(True)
        self.combo_panel.clear()
        self.combo_panel.addItem(tr("common.none"), "None")
        self.combo_panel.addItems(all_cols)
        set_combo_by_value(self.combo_panel, curr_panel)
        self.combo_panel.blockSignals(False)

        self.on_tab_changed(self.tab_widget.currentIndex())
        set_combo_by_value(self.combo_x, curr_x)
        set_combo_by_value(self.combo_y, curr_y)
        set_combo_by_value(self.combo_y2, curr_y2)

        self.data_table.set_dataframe(
            self.data_manager.filtered_df if self.data_manager.filtered_df is not None else df
        )
        self.props_panel.set_available_columns(all_cols, num_cols)
        self.ml_settings_panel.populate_target(df)
        self.pivot_table_widget.update_columns()

    def on_pivot_send_to_plots(self, flat_df):
        if flat_df is None or flat_df.empty:
            return
        self.data_manager.activate_pivot_dataframe(flat_df)
        self.on_data_loaded(self.data_manager.df)
        self.return_to_plots()
        self.tab_widget.setCurrentIndex(0)
        self.statusBar().showMessage(tr("pivot.loaded_as_active", rows=len(flat_df), cols=flat_df.shape[1]), 6000)

    def on_restore_original_dataset(self):
        if self.data_manager.restore_original_dataframe():
            self.on_data_loaded(self.data_manager.df)
            self.data_table.set_dataframe(
                self.data_manager.filtered_df if self.data_manager.filtered_df is not None else self.data_manager.df,
                column_rounding=self.data_manager.column_rounding,
            )
            self.statusBar().showMessage(tr("pivot.restored_ok"), 5000)

    # ------------------------------------------------------------------ Column Rounding
    def on_round_column_requested(self, col: str, power: int, as_new_col: bool):
        if self.data_manager.df is None or col not in self.data_manager.df.columns:
            return
        from analysis.rounding import format_power10_badge, power10_step_label
        new_name = None
        if as_new_col:
            suffix = f"10e{power}" if power >= 0 else f"10e_{abs(power)}"
            candidate = f"{col}_{suffix}"
            # Avoid silently overwriting an unrelated column
            idx = 2
            while candidate in self.data_manager.df.columns:
                candidate = f"{col}_{suffix}_{idx}"
                idx += 1
            new_name = candidate

        try:
            target = self.data_manager.round_column(col, power, new_col_name=new_name)
        except Exception as exc:
            QMessageBox.critical(self, tr("common.error"), str(exc))
            return

        if as_new_col:
            self._refresh_columns_after_calc()
            self.data_table.set_column_rounding(self.data_manager.column_rounding)
            self.statusBar().showMessage(
                tr("round.status_new", col=col, target=target, badge=format_power10_badge(power), step=power10_step_label(power)),
                5000,
            )
        else:
            active_df = self.data_manager.filtered_df if self.data_manager.filtered_df is not None else self.data_manager.df
            self.data_table.set_dataframe(active_df, column_rounding=self.data_manager.column_rounding)
            self.update_plot()
            if self.tab_widget.currentWidget() is self.pivot_table_widget:
                self.pivot_table_widget.recompute()
            self.statusBar().showMessage(
                tr("round.status_applied", col=col, badge=format_power10_badge(power), step=power10_step_label(power)),
                5000,
            )

    def on_restore_column_requested(self, col: str):
        if not self.data_manager.restore_column_original(col):
            return
        active_df = self.data_manager.filtered_df if self.data_manager.filtered_df is not None else self.data_manager.df
        self.data_table.set_dataframe(active_df, column_rounding=self.data_manager.column_rounding)
        self.update_plot()
        if self.tab_widget.currentWidget() is self.pivot_table_widget:
            self.pivot_table_widget.recompute()
        self.statusBar().showMessage(tr("round.status_restored", col=col), 5000)
        
    def on_tab_changed(self, index):
        # Remember the style of the plot we are leaving and load the one of the plot we are entering
        self.config_store.set(self._active_kind, self.props_panel.build_config(self._active_kind))
        kind = KIND_BY_TAB.get(index)
        if kind:
            self._active_kind = kind
            self.props_panel.set_kind(kind)
            cfg = self.config_store.get(kind)
            self.props_panel.load_config(cfg)
            self.style_history.record(kind, cfg)
        
        # Switch variable lists based on tab
        if self.data_manager.df is not None:
            num_cols = self.data_manager.get_numeric_columns()
            cat_cols = self.data_manager.get_categorical_columns()
            all_cols = self.data_manager.get_column_names()
            
            curr_x = combo_value(self.combo_x)
            curr_y = combo_value(self.combo_y)
            
            self.combo_x.blockSignals(True)
            self.combo_y.blockSignals(True)
            self.combo_x.clear()
            self.combo_y.clear()
            
            if index in (3, 9): # Bar Plot & Pie / Donut
                self.combo_x.addItems(cat_cols if cat_cols else all_cols)
                self.combo_y.addItem(tr("common.none"), "None")
                self.combo_y.addItems(num_cols)
            elif index == 4: # Line Plot
                self.combo_x.addItems(all_cols)
                self.combo_y.addItems(num_cols)
            elif index == 2: # Boxplot
                self.combo_x.addItem(tr("common.none"), "None")
                self.combo_x.addItems(all_cols)
                self.combo_y.addItems(num_cols)
            else:
                self.combo_x.addItems(num_cols)
                self.combo_y.addItems(num_cols)
                
            set_combo_by_value(self.combo_x, curr_x)
            set_combo_by_value(self.combo_y, curr_y)
            
            self.combo_x.blockSignals(False)
            self.combo_y.blockSignals(False)
            
            curr_y2 = combo_value(self.combo_y2)
            self.combo_y2.blockSignals(True)
            self.combo_y2.clear()
            self.combo_y2.addItem(tr("common.none"), "None")
            self.combo_y2.addItems(num_cols)
            set_combo_by_value(self.combo_y2, curr_y2)
            self.combo_y2.blockSignals(False)

        show_y2 = index in [0, 4]
        self.lbl_y2.setVisible(show_y2)
        self.combo_y2.setVisible(show_y2)
        show_panel = index in [0, 1, 2, 3, 4]
        self.lbl_panel_by.setVisible(show_panel)
        self.combo_panel.setVisible(show_panel)

        # Don't plot automatically on tab change to avoid heavy processing
        # Just update the properties panel visibility
        self.props_panel.update_visibility(index)
        
    def on_ml_model_loaded(self, data):
        if not data: return
        
        features = data.get('ml_features', data.get('features', []))
        
        # Retrocompatibility: fetch new 'targets' or fallback to old 'target'
        targets = data.get('ml_targets', data.get('targets', []))
        if not targets:
            legacy_target = data.get('ml_target', data.get('target', ''))
            if legacy_target:
                targets = [legacy_target]
                
        task = data.get('ml_task', data.get('task', ''))
        tech = data.get('ml_tech', data.get('tech', ''))
        
        # 1. Update side variables
        self.var_list.blockSignals(True)
        for i in range(self.var_list.count()):
            item = self.var_list.item(i)
            if item.text() in features:
                item.setCheckState(Qt.CheckState.Checked)
            else:
                item.setCheckState(Qt.CheckState.Unchecked)
        self.var_list.blockSignals(False)
        
        # 2. Ensure we are in ML mode
        if self.central_stack.currentIndex() != 2:
            self.toggle_ml_mode()
        
        # 3. Update ML panel combos
        if tech:
            for i in range(self.ml_tab_widget.count()):
                if self.ml_tab_widget.tabText(i) == tech:
                    self.ml_tab_widget.setCurrentIndex(i)
                    break
            
        if task:
            set_combo_by_value(self.ml_settings_panel.combo_task, task)
            
        if targets:
            self.ml_settings_panel.set_selected_targets(targets)
            
        ml_model = data.get('ml_model')
        if ml_model:
            active_ml = self.get_active_ml_widget()
            if active_ml:
                active_ml.trained_model = ml_model
                active_ml.model_features = features
                active_ml.model_targets = targets
                active_ml.model_task = task
                active_ml.model_tech = tech
                active_ml.model_loaded.emit({
                    'features': features,
                    'targets': targets,
                    'task': task,
                    'tech': tech
                })
            
        self.update_plot()
        
    def update_plot(self):
        if self.data_manager.df is None:
            return
            
        x_col = combo_value(self.combo_x)
        y_col = combo_value(self.combo_y)
        color_col = combo_value(self.combo_color)
        color_rule = self.edit_color_rule.text().strip()
        
        df = self.data_manager.filtered_df if self.data_manager.filtered_df is not None else self.data_manager.df
        
        if color_rule:
            try:
                df = df.copy()
                for col_name in df.columns:
                    if " " in col_name and col_name in color_rule:
                        if f"`{col_name}`" not in color_rule:
                            color_rule = color_rule.replace(col_name, f"`{col_name}`")
                df['_color_rule'] = df.eval(color_rule).astype(str)
                color_col = '_color_rule'
            except Exception as e:
                from utils.logger import logger
                logger.error(f"Error evaluating color rule: {e}")

        # Continuous (numeric) colors on the scatter use a colorbar: no per-category colors/series
        continuous = False
        if (self.central_stack.currentIndex() == 0 and self.tab_widget.currentIndex() == 0
                and color_col and color_col != "None" and color_col in df.columns):
            from plots.style.series import is_continuous_color
            continuous = is_continuous_color(df[color_col].dropna(), self.props_panel.build_config('scatter'))
        color_key = (color_col, continuous)
        if not hasattr(self, 'last_color_col') or self.last_color_col != color_key:
            self.last_color_col = color_key
            if color_col and color_col != "None" and color_col in df.columns and not continuous:
                unique_cats = df[color_col].dropna().unique().tolist()
                self.props_panel.update_categorical_colors(unique_cats)
            else:
                self.props_panel.update_categorical_colors([])
                
        # Get properties AFTER updating categories, so we get the new dictionary
        self.plot_properties = self.props_panel.get_current_properties()
        self.plot_properties['y2_col'] = combo_value(self.combo_y2)
        
        if self.central_stack.currentIndex() == 1:
            self.update_outlier_plot()
            return
        elif self.central_stack.currentIndex() == 3:
            return self.optimization_widget.plot_widget
        elif self.central_stack.currentIndex() == 2:
            selected_cols = []
            for i in range(self.var_list.count()):
                item = self.var_list.item(i)
                if item.checkState() == Qt.CheckState.Checked:
                    selected_cols.append(item.text())
            active_ml = self.get_active_ml_widget()
            if active_ml:
                # Do not leak Normal-tab custom title/axis labels into the ML Hub plots
                ml_props = dict(self.plot_properties, custom_title='', custom_xlabel='', custom_ylabel='')
                active_ml.plot_data(df, selected_cols, x_col, y_col, color_col, ml_props)
            return
            
        current_idx = self.tab_widget.currentIndex()
        self.props_panel.update_visibility(current_idx)
        
        panel_col = combo_value(self.combo_panel)
        if current_idx == 0: # Scatter
            self.facet_scatter.render(df, panel_col, lambda w, d, p: w.plot_data(d, x_col, y_col, color_col, p), self.plot_properties)
        elif current_idx == 1: # Histogram
            self.facet_histogram.render(df, panel_col, lambda w, d, p: w.plot_data(d, x_col, color_col, p), self.plot_properties)
        elif current_idx == 2: # Boxplot
            selected_cols = []
            for i in range(self.var_list.count()):
                item = self.var_list.item(i)
                if item.checkState() == Qt.CheckState.Checked:
                    selected_cols.append(item.text())
            
            props = self.plot_properties.copy()
            props['box_group_cols'] = selected_cols
            self.facet_boxplot.render(df, panel_col, lambda w, d, p: w.plot_data(d, x_col, y_col, color_col, p), props)
        elif current_idx == 3: # Bar Plot
            self.facet_barplot.render(df, panel_col, lambda w, d, p: w.plot_data(d, x_col, y_col, color_col, p), self.plot_properties)
        elif current_idx == 4: # Line Plot
            self.facet_lineplot.render(df, panel_col, lambda w, d, p: w.plot_data(d, x_col, y_col, color_col, p), self.plot_properties)
        elif current_idx == 5: # Parallel Coordinates
            selected_cols = []
            for i in range(self.var_list.count()):
                item = self.var_list.item(i)
                if item.checkState() == Qt.CheckState.Checked:
                    selected_cols.append(item.text())
            self.plot_parallel.plot_data(df, selected_cols, color_col, self.plot_properties)
        elif current_idx == 6: # Correlation
            selected_cols = []
            for i in range(self.var_list.count()):
                item = self.var_list.item(i)
                if item.checkState() == Qt.CheckState.Checked:
                    selected_cols.append(item.text())
            self.plot_corr.plot_data(df, selected_cols, self.plot_properties)
        elif current_idx == 7: # Control Chart (I-MR)
            target_col = y_col if (y_col and y_col != "None") else x_col
            self.plot_imr.plot_data(df, target_col, self.plot_properties)
        elif current_idx == 8: # Normal Probability Plot
            target_col = y_col if (y_col and y_col != "None") else x_col
            self.plot_probplot.plot_data(df, target_col, self.plot_properties)
        elif current_idx == 9: # Pie / Donut
            self.plot_pie.plot_data(df, x_col, y_col, self.plot_properties)
            self.props_panel.update_categorical_colors(self.plot_pie.last_categories)
        elif current_idx == 10: # Radar
            selected_vars = [self.var_list.item(i).text() for i in range(self.var_list.count())
                             if self.var_list.item(i).checkState() == Qt.CheckState.Checked]
            self.plot_radar.plot_data(df, selected_vars, color_col, self.plot_properties)
            self.props_panel.update_categorical_colors(self.plot_radar.last_categories)

    def on_data_error(self, err_msg):
        self.progress_bar.hide()
        QMessageBox.critical(self, "Error Loading Data", f"An error occurred:\n{err_msg}")
        self.statusBar().showMessage("Error loading data.")
        
    def on_filter_applied(self, filtered_df):
        self.data_table.set_dataframe(filtered_df)
        self.statusBar().showMessage(tr("status.filtered", rows=filtered_df.shape[0]))
        if self.central_stack.currentWidget() is self.pivot_table_widget:
            self.pivot_table_widget.recompute()
        else:
            self.update_plot()
        
    # Properties that only change how the plot looks (applied without recomputing the data)
    STYLE_ONLY_KEYS = {'custom_title', 'custom_xlabel', 'custom_ylabel', 'decimals_x', 'decimals_y',
                       'show_grid_x', 'show_grid_y'}

    def on_properties_changed(self, props):
        # Debounce: spin boxes/sliders can emit many changes in a row
        self._pending_props = props
        self._props_timer.start()

    def _flush_properties(self):
        props, self._pending_props = self._pending_props, None
        if props is None:
            return
        props['y2_col'] = combo_value(self.combo_y2)
        if props.get('style') is not None:
            self.style_history.record(self._active_kind, props['style'])
        previous = self.plot_properties
        self.plot_properties = props
        if self._try_restyle(props, previous):
            return
        self.update_plot()

    def _try_restyle(self, props, previous):
        """Fast path: when only style options changed, restyle the current plot without touching the data."""
        if self.data_manager.df is None or self.central_stack.currentIndex() != 0:
            return False
        widget = self.get_current_plot_widget()
        if widget is None or not hasattr(widget, 'restyle'):
            return False
        keys = (set(props) | set(previous)) - {'style'}
        changed = {k for k in keys if props.get(k) != previous.get(k)}
        if not changed <= self.STYLE_ONLY_KEYS:
            return False
        # Series style (visibility, order, markers, labels) changes the drawn items: needs a full render
        new_style, old_style = props.get('style'), previous.get('style')
        if new_style is not None and old_style is not None:
            if (new_style.series != old_style.series
                    or new_style.category_order != old_style.category_order
                    or new_style.color != old_style.color
                    or new_style.y2_color != old_style.y2_color
                    or new_style.y2_style != old_style.y2_style
                    or new_style.options != old_style.options):
                return False
        return widget.restyle(props)

    def collect_plot_styles(self):
        self.config_store.set(self._active_kind, self.props_panel.build_config(self._active_kind))
        return self.config_store.to_dict()

    def restore_plot_styles(self, data):
        self.config_store = ConfigStore.from_dict(data)
        cfg = self.config_store.get(self._active_kind)
        self.props_panel.load_config(cfg)
        self.style_history.clear()
        self.style_history.record(self._active_kind, cfg)

    # ------------------------------------------------------------------ interactivity (Phase 5)
    def toggle_crosshair(self, enabled: bool):
        for pw in (self.plot_scatter, self.plot_histogram, self.plot_boxplot, self.plot_barplot,
                   self.plot_lineplot, self.plot_imr, self.plot_probplot):
            pw.set_crosshair(enabled)

    def reset_current_view(self):
        w = self.get_current_plot_widget()
        if w is not None and hasattr(w, "reset_view"):
            w.reset_view()
        elif w is not None and hasattr(w, "plot_widget"):
            w.plot_widget.autoRange()

    def on_plot_element_activated(self, section: str):
        self.props_dock.show()
        self.props_dock.raise_()
        widget = self.props_panel.focus_section(section)
        if widget is not None and hasattr(self, "props_scroll"):
            self.props_scroll.ensureWidgetVisible(widget)

    def on_plot_point_clicked(self, row_idx: int):
        if row_idx < 0 or row_idx >= self.data_table.table_model.rowCount():
            return
        self.data_table.selectRow(row_idx)
        idx = self.data_table.table_model.index(row_idx, 0)
        self.data_table.scrollTo(idx)

    def _apply_history_config(self, cfg):
        if cfg is None:
            return
        self.config_store.set(self._active_kind, cfg)
        self.props_panel.load_config(cfg)
        props = self.props_panel.get_current_properties()
        props['y2_col'] = combo_value(self.combo_y2)
        previous = self.plot_properties
        self.plot_properties = props
        if not self._try_restyle(props, previous):
            self.update_plot()

    def undo_style(self):
        self._apply_history_config(self.style_history.undo(self._active_kind))

    def redo_style(self):
        self._apply_history_config(self.style_history.redo(self._active_kind))
        
    def export_data_xlsx(self):
        df = self.data_manager.filtered_df if self.data_manager.filtered_df is not None else self.data_manager.df
        if df is None or df.empty:
            QMessageBox.warning(self, "Export Error", "No data available to export.")
            return
            
        file_name, _ = QFileDialog.getSaveFileName(self, "Save Data", "", "Excel Files (*.xlsx)")
        if file_name:
            if not file_name.endswith('.xlsx'):
                file_name += '.xlsx'
            from exports.exporter import export_data
            export_data(df, file_name)
            self.statusBar().showMessage(tr("status.exported_data", file=file_name))

    def get_current_plot_widget(self):
        if self.central_stack.currentIndex() == 1:
            return self.outlier_plot
        elif self.central_stack.currentIndex() == 3:
            return self.optimization_widget.plot_widget
        elif self.central_stack.currentIndex() == 2:
            return self.get_active_ml_widget()
            
        current_idx = self.tab_widget.currentIndex()
        if current_idx == 0: return self.facet_scatter if self.facet_scatter.is_faceted else self.plot_scatter
        elif current_idx == 1: return self.facet_histogram if self.facet_histogram.is_faceted else self.plot_histogram
        elif current_idx == 2: return self.facet_boxplot if self.facet_boxplot.is_faceted else self.plot_boxplot
        elif current_idx == 3: return self.facet_barplot if self.facet_barplot.is_faceted else self.plot_barplot
        elif current_idx == 4: return self.facet_lineplot if self.facet_lineplot.is_faceted else self.plot_lineplot
        elif current_idx == 5: return self.plot_parallel
        elif current_idx == 6: return self.plot_corr
        elif current_idx == 7: return self.plot_imr
        elif current_idx == 8: return self.plot_probplot
        elif current_idx == 9: return self.plot_pie
        elif current_idx == 10: return self.plot_radar
        return None

    def export_plot(self, ext="png"):
        if self.data_manager.df is None and self.central_stack.currentIndex() != 3:
            QMessageBox.warning(self, "Export Error", "No plot available to export.")
            return
            
        file_name, _ = QFileDialog.getSaveFileName(self, f"Save Plot", "", f"{ext.upper()} Files (*.{ext})")
        if not file_name:
            return
            
        try:
            widget = self.get_current_plot_widget()
            
            
            if widget is None: return
                
            if ext == "png":
                pixmap = widget.grab()
                pixmap.save(file_name, 'PNG')
            elif ext == "pdf":
                from PyQt6.QtPrintSupport import QPrinter
                from PyQt6.QtGui import QPainter
                printer = QPrinter(QPrinter.PrinterMode.PrinterResolution)
                printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
                printer.setOutputFileName(file_name)
                painter = QPainter(printer)
                widget.render(painter)
                painter.end()
                
            self.statusBar().showMessage(tr("status.exported_plot", file=file_name))
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export plot:\n{str(e)}")

    def export_plot_png(self):
        self.export_plot("png")
        
    def export_plot_pdf(self):
        self.export_plot("pdf")

    def _build_publication_figure(self, width_in=8.0, height_in=5.0, dpi=300, transparent=False):
        """Returns a Matplotlib Figure for the 5 standard plots, or None for other views."""
        if self.central_stack.currentIndex() != 0 or self.data_manager.df is None:
            return None
        kind = KIND_BY_TAB.get(self.tab_widget.currentIndex())
        if kind not in ("scatter", "hist", "box", "bar", "line", "pie", "radar"):
            return None
        df = self.data_manager.filtered_df if self.data_manager.filtered_df is not None else self.data_manager.df
        color_col = combo_value(self.combo_color)
        color_rule = self.edit_color_rule.text().strip()
        if color_rule:
            try:
                df = df.copy()
                for col_name in df.columns:
                    if " " in col_name and col_name in color_rule and f"`{col_name}`" not in color_rule:
                        color_rule = color_rule.replace(col_name, f"`{col_name}`")
                df['_color_rule'] = df.eval(color_rule).astype(str)
                color_col = '_color_rule'
            except Exception:
                pass
        from exports.mpl_renderer import build_figure
        props = self.props_panel.get_current_properties()
        props['y2_col'] = combo_value(self.combo_y2)
        selected_vars = [self.var_list.item(i).text() for i in range(self.var_list.count())
                         if self.var_list.item(i).checkState() == Qt.CheckState.Checked]
        return build_figure(
            df, kind, combo_value(self.combo_x), combo_value(self.combo_y),
            color_col=color_col, y2_col=combo_value(self.combo_y2),
            panel_col=combo_value(self.combo_panel), props=props,
            width_in=width_in, height_in=height_in, dpi=dpi, transparent=transparent,
            selected_vars=selected_vars,
        )

    def export_plot_publication(self):
        if self.data_manager.df is None and self.central_stack.currentIndex() != 3:
            QMessageBox.warning(self, "Export Error", "No plot available to export.")
            return
        from ui.export_dialog import ExportPlotDialog
        dlg = ExportPlotDialog(self)
        if dlg.exec() != ExportPlotDialog.DialogCode.Accepted:
            return
        s = dlg.get_settings()
        ext = s["ext"]
        file_name, _ = QFileDialog.getSaveFileName(self, "Export Publication Plot", "", f"{ext.upper()} Files (*.{ext})")
        if not file_name:
            return
        if not file_name.lower().endswith(f".{ext}"):
            file_name += f".{ext}"
        try:
            fig = self._build_publication_figure(s["width_in"], s["height_in"], s["dpi"], s["transparent"])
            if fig is not None:
                from exports.mpl_renderer import export_figure
                export_figure(fig, file_name, dpi=s["dpi"], transparent=s["transparent"])
                self.statusBar().showMessage(tr("status.exported_pub", file=file_name), 5000)
                return
            # Fallback for non-standard plots (ML / Parallel / Correlation / Optimization)
            self.export_plot("png" if ext == "svg" else ext)
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export plot:\n{str(e)}")

    def copy_plot_to_clipboard(self):
        if self.data_manager.df is None and self.central_stack.currentIndex() != 3:
            return
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtGui import QImage
        try:
            fig = self._build_publication_figure(width_in=8.0, height_in=5.0, dpi=200)
            if fig is not None:
                from exports.mpl_renderer import figure_to_png_bytes
                img = QImage.fromData(figure_to_png_bytes(fig, dpi=200), "PNG")
                QApplication.clipboard().setImage(img)
            else:
                widget = self.get_current_plot_widget()
                if widget is not None:
                    QApplication.clipboard().setPixmap(widget.grab())
            self.statusBar().showMessage(tr("status.copied"), 4000)
        except Exception as e:
            QMessageBox.critical(self, "Clipboard Error", str(e))
        
    def add_plot_to_report(self):
        if self.data_manager.df is None and self.central_stack.currentIndex() != 3:
            QMessageBox.warning(self, "Warning", "No data loaded!")
            return
            
        import os
        

            
        img_name = f"plot_{len(self.report_panel.images) + 1}.png"
        img_path = os.path.join(self.report_panel.temp_dir, img_name)
        
        try:
            fig = self._build_publication_figure(width_in=9.6, height_in=5.4, dpi=300)
            if fig is not None:
                from exports.mpl_renderer import export_figure
                export_figure(fig, img_path, dpi=300)
                self.report_panel.add_image(img_path)
                self.statusBar().showMessage(tr("status.added_gallery"))
                return
            widget = self.get_current_plot_widget()
            if widget:
                pixmap = widget.grab()
                pixmap.save(img_path, 'PNG')
                self.report_panel.add_image(img_path)
                self.statusBar().showMessage("Plot added to Gallery.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to add plot to report:\n{str(e)}")

    def show_help_dialog(self):
        dialog = HelpDialog(self)
        dialog.exec()

    def contact_developer(self):
        from PyQt6.QtGui import QDesktopServices
        from PyQt6.QtCore import QUrl
        url = QUrl("mailto:quantyx-team@outlook.com.br?subject=Suporte Quantyx&body=Hello,%0D%0A%0D%0AI would to like to talk about the Quantyx.")
        QDesktopServices.openUrl(url)

    def save_project(self):
        if self.data_manager.df is None:
            QMessageBox.warning(self, "Warning", "No data to save.")
            return
            
        file_name, _ = QFileDialog.getSaveFileName(self, "Save Project", "", "Quantyx Project (*.quantyx)")
        if not file_name: return
        
        try:
            gallery_bytes = []
            for path in self.report_panel.images:
                try:
                    with open(path, "rb") as f:
                        gallery_bytes.append(f.read())
                except:
                    pass
                
            active_ml = self.get_active_ml_widget()
            ml_data = {}
            if active_ml:
                ml_data = {
                    'ml_model': active_ml.trained_model,
                    'ml_features': active_ml.model_features,
                    'ml_targets': getattr(active_ml, 'model_targets', []),
                    'ml_task': getattr(active_ml, 'model_task', ''),
                    'ml_tech': getattr(active_ml, 'model_tech', '')
                }
            
            data = {
                'df': self.data_manager.df,
                'filtered_df': self.data_manager.filtered_df,
                'calculated_columns': list(self.data_manager.calculated_columns),
                'column_rounding': dict(self.data_manager.column_rounding),
                'column_originals': dict(self.data_manager._column_originals),
                'filters': self.filter_panel.active_filters,
                'gallery_bytes': gallery_bytes,
                'plot_styles': self.collect_plot_styles(),
                **ml_data
            }
            
            joblib.dump(data, file_name)
            QMessageBox.information(self, "Success", "Project saved successfully!")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def load_project(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Load Project", "", "Quantyx Project (*.quantyx)")
        if not file_name: return
        
        try:
            data = joblib.load(file_name)
            
            # 1. Data
            df = data['df']
            self.data_manager.df = df
            self.data_manager.filtered_df = data['filtered_df']
            self.data_manager.calculated_columns = list(data.get('calculated_columns', []))
            self.data_manager.column_rounding = dict(data.get('column_rounding', {}))
            self.data_manager._column_originals = dict(data.get('column_originals', {}))
            
            # Repopulate variables in UI (similar to on_data_loaded)
            self.var_list.clear()
            for col in df.columns.tolist():
                item = QListWidgetItem(col)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Unchecked)
                self.var_list.addItem(item)
                
            num_cols = self.data_manager.get_numeric_columns()
            self.combo_x.blockSignals(True)
            self.combo_y.blockSignals(True)
            self.combo_color.blockSignals(True)
            
            self.combo_x.clear()
            self.combo_y.clear()
            self.combo_x.addItems(num_cols)
            self.combo_y.addItems(num_cols)
            
            self.combo_color.clear()
            self.combo_color.addItem(tr("common.none"), "None")
            self.combo_color.addItems(df.columns.tolist())
            
            self.combo_y2.blockSignals(True)
            self.combo_y2.clear()
            self.combo_y2.addItem(tr("common.none"), "None")
            self.combo_y2.addItems(num_cols)
            self.combo_y2.blockSignals(False)
            
            self.combo_panel.blockSignals(True)
            self.combo_panel.clear()
            self.combo_panel.addItem(tr("common.none"), "None")
            self.combo_panel.addItems(df.columns.tolist())
            self.combo_panel.blockSignals(False)
            
            self.combo_x.blockSignals(False)
            self.combo_y.blockSignals(False)
            self.combo_color.blockSignals(False)
            
            self.data_table.set_dataframe(
                self.data_manager.filtered_df if self.data_manager.filtered_df is not None else self.data_manager.df,
                column_rounding=self.data_manager.column_rounding,
            )
            
            # 2. Filters
            self.filter_panel.active_filters = data.get('filters', [])
            self.filter_panel.list_active_filters.clear()
            for f in self.filter_panel.active_filters:
                if f['type'] == 'numeric':
                    self.filter_panel.list_active_filters.addItem(f"{f['col']} {f['cond']} {f['val']}")
                else:
                    self.filter_panel.list_active_filters.addItem(f"{f['col']} in {f['val']}")
            self.filter_panel.update_columns()
            self.props_panel.set_available_columns(df.columns.tolist(), num_cols)
            self.pivot_table_widget.update_columns()
            if self.central_stack.currentWidget() is self.home_page:
                self.return_to_plots()
            
            # 3. Variables Panel - Handled above
            
            # 4. Gallery
            self.report_panel.list_widget.clear()
            self.report_panel.images = []
            
            if not os.path.exists(self.report_panel.temp_dir):
                os.makedirs(self.report_panel.temp_dir)
                
            for idx, b in enumerate(data.get('gallery_bytes', [])):
                img_name = f"plot_loaded_{idx}.png"
                img_path = os.path.join(self.report_panel.temp_dir, img_name)
                
                with open(img_path, "wb") as f:
                    f.write(b)
                    
                self.report_panel.add_image(img_path)
                
            # 4.5 Plot styles (projects saved before this feature simply keep the defaults)
            self.restore_plot_styles(data.get('plot_styles'))
                
            # 5. ML Model
            ml_model = data.get('ml_model')
            if ml_model:
                self.on_ml_model_loaded(data)
            QMessageBox.information(self, "Success", "Project loaded successfully!")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def check_updates_async(self):
        from utils.threads import Worker
        worker = Worker(self._fetch_latest_version)
        worker.signals.result.connect(self._on_update_check_result)
        self.threadpool.start(worker)

    def _fetch_latest_version(self):
        import urllib.request
        import json
        try:
            # Consulta a API de releases do repositório público
            api_url = "https://api.github.com/repos/Krigsrosa/quantyx/releases/latest"
            
            req = urllib.request.Request(api_url, headers={'User-Agent': 'Quantyx-App'})
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode('utf-8'))
                
                # O título da release está em 'name' (ex: "Quantyx 1.1.0")
                # Extraímos a versão removendo a palavra "Quantyx "
                release_name = data.get('name', '')
                latest_version = release_name.replace('Quantyx ', '').strip()
                if not latest_version:
                    latest_version = data.get('tag_name', '').replace('v', '').strip()
                    
                # A URL que abriremos é a página da release para o usuário baixar o executável
                release_url = data.get('html_url', '')
                
                return latest_version, release_url
        except Exception as e:
            logger.error(f"Error checking updates on GitHub: {e}")
            return None

    def _on_update_check_result(self, result):
        if not result:
            return
            
        latest_version, release_url = result
        if not latest_version:
            return
            
        from utils.version import __version__
        
        # Comparação simples (ex: "1.2" > "1.1")
        try:
            def parse_v(v): return tuple(map(int, v.split('.')))
            has_update = parse_v(latest_version) > parse_v(__version__)
        except ValueError:
            has_update = latest_version != __version__
            
        if has_update:
            msg = QMessageBox(self)
            msg.setWindowTitle(tr("msg.update_title"))
            msg.setText(tr("msg.update_body", latest=latest_version, current=__version__))
            msg.setInformativeText(tr("msg.update_question"))
            msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            msg.setDefaultButton(QMessageBox.StandardButton.Yes)
            
            if msg.exec() == QMessageBox.StandardButton.Yes:
                import webbrowser
                if release_url:
                    webbrowser.open(release_url)
