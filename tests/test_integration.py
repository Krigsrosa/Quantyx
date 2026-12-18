"""Integration tests: properties panel and main window wiring."""
import pytest
from PyQt6.QtCore import Qt


def test_properties_panel_grid_and_sections_visibility(qapp):
    from widgets.properties_panel import PropertiesPanel
    panel = PropertiesPanel()
    panel.chk_grid_x.setChecked(False)
    props = panel.get_current_properties()
    assert props['show_grid_x'] is False and props['show_grid_y'] is True
    panel.show()
    for tab in range(5):
        panel.update_visibility(tab)
        assert panel.sec_annotations.isVisibleTo(panel) and panel.sec_options.isVisibleTo(panel)
    panel.update_visibility(6)
    assert not panel.sec_annotations.isVisibleTo(panel) and panel.w_theme.isVisibleTo(panel)


def test_every_tab_renders_and_theme_toggle_works(qapp, main_window):
    from utils.theme_manager import ThemeManager
    w = main_window
    for idx in range(w.tab_widget.count()):
        w.tab_widget.setCurrentIndex(idx)
        w.update_plot()
    was_dark = ThemeManager.is_dark()
    try:
        w.toggle_theme()      # used to raise AttributeError (plot_ml)
        w.toggle_theme()
    finally:
        ThemeManager.set_theme(was_dark)


# ------------------------------------------------------------------ advanced style wiring
def test_panel_config_roundtrip(qapp):
    from widgets.properties_panel import PropertiesPanel
    from plots.style import PlotConfig, FontStyle
    panel = PropertiesPanel()
    cfg = PlotConfig(kind="scatter")
    cfg.title.text = "T"; cfg.subtitle.text = "S"; cfg.footnote.text = "F"
    cfg.title.font = FontStyle(size=14, bold=True)
    cfg.figure.background = "#112233"
    cfg.x_axis.label = "XL"; cfg.x_axis.decimals = 3; cfg.x_axis.grid = False
    cfg.x_axis.min = 1.5; cfg.x_axis.max = 9.0; cfg.x_axis.tick_rotation = 45
    cfg.x_axis.tick_format = "thousands"; cfg.x_axis.major_step = 2.0; cfg.x_axis.minor_ticks = False
    cfg.y_axis.scale = "log"; cfg.y_axis.reverse = True; cfg.y_axis.grid_alpha = 0.5; cfg.y_axis.grid_style = "dash"
    cfg.y_axis.tick_font.size = 9.0; cfg.y_axis.label_font.size = 12.0
    panel.set_kind("scatter")
    panel.load_config(cfg)
    assert panel.build_config("scatter") == cfg
    assert panel.get_current_properties()["style"] == cfg


def test_panel_log_scale_only_for_capable_plots(qapp):
    from widgets.properties_panel import PropertiesPanel
    panel = PropertiesPanel()
    panel.update_visibility(0)
    assert panel.y_editor.combo_scale.isEnabled()          # scatter
    panel.update_visibility(2)
    assert not panel.y_editor.combo_scale.isEnabled()      # boxplot
    assert panel.build_config("box").y_axis.scale == "linear"


def test_style_is_kept_per_plot_kind_when_switching_tabs(qapp, main_window):
    w = main_window
    panel = w.props_panel
    w.tab_widget.setCurrentIndex(2)                         # boxplot
    panel.edit_title.setText("Box title")
    panel.x_editor.edit_min.setText("0.5")
    w.tab_widget.setCurrentIndex(0)                         # scatter: starts clean
    assert panel.edit_title.text() == "" and panel.x_editor.edit_min.text() == ""
    panel.edit_title.setText("Scatter title")
    w.tab_widget.setCurrentIndex(2)                         # back to boxplot: restored
    assert panel.edit_title.text() == "Box title" and panel.x_editor.edit_min.text() == "0.5"
    styles = w.collect_plot_styles()
    assert styles["box"]["title"]["text"] == "Box title"
    assert styles["scatter"]["title"]["text"] == "Scatter title"


def test_style_only_change_does_not_recompute_data(qapp, main_window):
    w = main_window
    w.tab_widget.setCurrentIndex(2)
    w.combo_x.setCurrentText("grp")
    w.combo_y.setCurrentText("y")
    w.update_plot()
    plot = w.plot_boxplot
    items = list(plot.plot_widget.getPlotItem().items)
    assert items

    w.props_panel.edit_title.setText("Fast title")
    w.props_panel.edit_title.editingFinished.emit()
    w._props_timer.stop(); w._flush_properties()
    assert list(plot.plot_widget.getPlotItem().items) == items          # same items: no re-render
    assert "Fast title" in plot.plot_widget.getPlotItem().titleLabel.text

    w.props_panel.y_editor.edit_min.setText("20")
    w.props_panel.y_editor.edit_min.editingFinished.emit()
    w._props_timer.stop(); w._flush_properties()
    assert list(plot.plot_widget.getPlotItem().items) == items
    assert plot.plot_widget.getPlotItem().vb.viewRange()[1][0] == 20.0

    w.props_panel.chk_means.setChecked(True)                            # data-affecting option -> re-render
    w._props_timer.stop(); w._flush_properties()
    assert list(plot.plot_widget.getPlotItem().items) != items


def test_property_changes_are_debounced(qapp, main_window):
    import time
    w = main_window
    calls = []
    w._props_timer.timeout.disconnect()
    w._props_timer.timeout.connect(lambda: calls.append(1))
    for _ in range(5):
        w.on_properties_changed({"a": 1})
    assert w._props_timer.isActive() and calls == []
    t0 = time.time()
    while not calls and time.time() - t0 < 2:
        qapp.processEvents()
    time.sleep(0.05); qapp.processEvents()
    assert calls == [1]                                                  # five changes -> one update


def test_project_styles_roundtrip(qapp, main_window):
    w = main_window
    w.props_panel.edit_footnote.setText("Src")
    data = w.collect_plot_styles()
    w.props_panel.edit_footnote.setText("")
    w.restore_plot_styles(data)
    assert w.props_panel.edit_footnote.text() == "Src"
    w.restore_plot_styles(None)                                          # projects from older versions
    assert w.props_panel.edit_footnote.text() == ""


def test_theme_contrast_dark_and_light(qapp, main_window, df):
    """Regression: tooltips, collapsible section headers and custom-bg plots must keep readable contrast."""
    from PyQt6.QtGui import QPalette
    from utils.theme_manager import ThemeManager
    from plots.style import load_preset

    was_dark = ThemeManager.is_dark()
    try:
        for dark in (True, False):
            ThemeManager.set_theme(dark)
            pal = qapp.palette()
            # Tooltip text and background must never be the same color
            assert pal.color(QPalette.ColorRole.ToolTipBase) != pal.color(QPalette.ColorRole.ToolTipText)
            expected_txt = "#ffffff" if dark else "#000000"
            assert expected_txt in qapp.styleSheet()

        # Even in Dark Mode, plot area stays white with black axes by default
        ThemeManager.set_theme(True)
        ThemeManager.apply_to_plots(main_window)
        main_window.plot_scatter.plot_data(df, "x", "y", None, {})
        assert main_window.plot_scatter.plot_widget.backgroundBrush().color().name() == "#ffffff"
        assert main_window.plot_scatter.plot_widget.getAxis("left").textPen().color().name() == "#000000"

        # Applying a light preset (Minitab) while app is in dark mode must use black axis text on white bg
        ThemeManager.set_theme(True)
        cfg = load_preset("Minitab", "scatter")
        main_window.plot_scatter.plot_data(df, "x", "y", None, {"style": cfg})
        assert main_window.plot_scatter.plot_widget.getAxis("left").textPen().color().name() == "#000000"

        # Applying a dark preset while app is in light mode must use light axis text on dark bg
        ThemeManager.set_theme(False)
        cfg_d = load_preset("Dark Presentation", "scatter")
        main_window.plot_scatter.plot_data(df, "x", "y", None, {"style": cfg_d})
        assert main_window.plot_scatter.plot_widget.getAxis("left").textPen().color().lightness() > 180
    finally:
        ThemeManager.set_theme(was_dark)


def test_plot_options_marker_updates_with_hue_and_legend_font_rerenders(qapp, main_window):
    """Regression: Marker in Plot Options must apply even with Color by; legend font size must re-render HTML."""
    import pyqtgraph as pg
    w = main_window
    w.tab_widget.setCurrentIndex(0)
    w.combo_x.setCurrentText("x")
    w.combo_y.setCurrentText("y")
    w.combo_color.setCurrentText("grp")
    w.update_plot()

    # Change marker in Plot Options -> must update every category series
    w.props_panel.options_editor.sc_marker.setCurrentText("s")
    w._props_timer.stop(); w._flush_properties()
    items = [i for i in w.plot_scatter.plot_widget.getPlotItem().items if isinstance(i, pg.PlotDataItem)]
    assert items and all(i.opts["symbol"] == "s" for i in items)

    # Change legend font size -> existing LabelItem HTML must contain the new pt size
    w.props_panel.spin_legend_size.setValue(16)
    w._props_timer.stop(); w._flush_properties()
    legend = w.plot_scatter.plot_widget.getPlotItem().legend
    assert legend is not None and len(legend.items) == 3
    for _sample, lbl in legend.items:
        assert "16pt" in lbl.item.toHtml()


def test_ml_hub_does_not_inherit_scatter_custom_title(qapp, main_window):
    """Regression: switching to ML Hub must not reuse the Scatter tab's custom title/axis labels."""
    w = main_window
    w.tab_widget.setCurrentIndex(0)
    w.props_panel.edit_title.setText("My Scatter Title")
    w.props_panel.edit_xlabel.setText("My Scatter X")
    w.props_panel.edit_ylabel.setText("My Scatter Y")

    w.toggle_ml_mode()
    pca_widget = w.ml_widgets["PCA"]
    assert pca_widget.last_props.get("custom_title") == ""
    assert pca_widget.last_props.get("custom_xlabel") == ""
    assert pca_widget.last_props.get("custom_ylabel") == ""
    w.return_to_plots()
