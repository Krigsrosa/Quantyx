import pyqtgraph as pg
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPalette, QColor
from PyQt6.QtCore import Qt

class ThemeManager:
    _is_dark = True

    @classmethod
    def set_theme(cls, dark: bool):
        cls._is_dark = dark
        
        # Save to settings
        from utils.config import load_settings, save_settings
        settings = load_settings()
        settings['is_dark_theme'] = dark
        save_settings(settings)
        
        app = QApplication.instance()
        if not app:
            return
            
        app.setStyle("Fusion")
        palette = QPalette()
        
        if dark:
            palette.setColor(QPalette.ColorRole.Window, QColor(53, 53, 53))
            palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
            palette.setColor(QPalette.ColorRole.Base, QColor(35, 35, 35))
            palette.setColor(QPalette.ColorRole.AlternateBase, QColor(53, 53, 53))
            palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(42, 42, 42))
            palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.white)
            palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
            palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(160, 160, 160))
            palette.setColor(QPalette.ColorRole.Button, QColor(53, 53, 53))
            palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
            palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
            palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
            palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
            palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.white)
            for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
                palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(135, 135, 135))
            # Plot area stays white with dark foreground even in Dark Mode (publication readability)
            pg.setConfigOption('background', 'w')
            pg.setConfigOption('foreground', 'k')
            tip_css = "QToolTip { color: #ffffff; background-color: #2a2a2a; border: 1px solid #666666; }"
            title_css = "QGroupBox::title { color: #ffffff; }"
            btn_css = "QToolButton { color: #ffffff; }"
        else:
            palette.setColor(QPalette.ColorRole.Window, QColor(240, 240, 240))
            palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.black)
            palette.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
            palette.setColor(QPalette.ColorRole.AlternateBase, QColor(240, 240, 240))
            palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(255, 255, 225))
            palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.black)
            palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.black)
            palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(110, 110, 110))
            palette.setColor(QPalette.ColorRole.Button, QColor(240, 240, 240))
            palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.black)
            palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
            palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
            palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
            palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.white)
            for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
                palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(145, 145, 145))
            pg.setConfigOption('background', 'w')
            pg.setConfigOption('foreground', 'k')
            tip_css = "QToolTip { color: #000000; background-color: #ffffe1; border: 1px solid #888888; }"
            title_css = "QGroupBox::title { color: #000000; }"
            btn_css = "QToolButton { color: #000000; }"
            
        app.setPalette(palette)
        app.setStyleSheet(f"{tip_css}\n{title_css}\n{btn_css}")
        
    @classmethod
    def apply_to_plots(cls, main_window):
        # Keep plot area white with black axes/text in both light and dark UI themes
        bg = 'w'
        fg = 'k'
        
        plot_widgets = [
            main_window.plot_scatter.plot_widget,
            main_window.plot_histogram.plot_widget,
            main_window.plot_boxplot.plot_widget,
            main_window.plot_barplot.plot_widget,
            main_window.plot_lineplot.plot_widget,
            main_window.plot_parallel.plot_widget,
            main_window.plot_corr.plot_widget,
            main_window.outlier_plot.plot_widget
        ]
        if hasattr(main_window, 'plot_imr'):
            plot_widgets.extend([main_window.plot_imr.plot_widget, main_window.plot_imr.mr_plot_widget])
        if hasattr(main_window, 'plot_probplot'):
            plot_widgets.append(main_window.plot_probplot.plot_widget)
        if hasattr(main_window, 'plot_pie'):
            plot_widgets.append(main_window.plot_pie.plot_widget)
        if hasattr(main_window, 'plot_radar'):
            plot_widgets.append(main_window.plot_radar.plot_widget)
        # One plot widget per ML technique (PCA, K-Means, ...)
        for ml_widget in getattr(main_window, 'ml_widgets', {}).values():
            plot_widgets.append(ml_widget.plot_widget)
        # Active facet panels
        for attr in ('facet_scatter', 'facet_histogram', 'facet_boxplot', 'facet_barplot', 'facet_lineplot'):
            fc = getattr(main_window, attr, None)
            if fc is not None:
                for fw in getattr(fc, 'facet_widgets', []):
                    if hasattr(fw, 'plot_widget'):
                        plot_widgets.append(fw.plot_widget)
        
        for pw in plot_widgets:
            pw.setBackground(bg)
            for axis_name in ['left', 'bottom', 'top', 'right']:
                axis = pw.getAxis(axis_name)
                if axis:
                    axis.setPen(fg)
                    axis.setTextPen(fg)
            # Update title color if needed
            if pw.plotItem.titleLabel.text:
                pw.setTitle(pw.plotItem.titleLabel.text, color=fg)

    @classmethod
    def is_dark(cls):
        return cls._is_dark
