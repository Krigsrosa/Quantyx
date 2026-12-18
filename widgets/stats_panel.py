from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTextBrowser
import pandas as pd
import numpy as np
from utils.i18n import tr

class DescriptiveStatsWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        self.browser = QTextBrowser()
        self.layout.addWidget(self.browser)
        
    def plot_data(self, df, col):
        if not col or col == "None" or col not in df.columns:
            self.browser.setHtml(f"<h3 style='color:gray; font-family:sans-serif;'>{tr('plot.stats_select')}</h3>")
            return
            
        data = df[col]
        
        # Build HTML
        html = f"<div style='font-family:sans-serif; padding:10px;'>"
        html += f"<h2>{tr('stats.heading')} <span style='color:#2980b9;'>{col}</span></h2>"
        html += "<table border='1' cellspacing='0' cellpadding='8' style='border-collapse: collapse; width:100%; max-width:500px;'>"
        
        if pd.api.types.is_numeric_dtype(data):
            stats = {
                tr("stats.count"): data.count(),
                tr("stats.missing"): data.isna().sum(),
                tr("stats.mean"): data.mean(),
                tr("stats.median"): data.median(),
                tr("stats.std"): data.std(),
                tr("stats.var"): data.var(),
                tr("stats.min"): data.min(),
                tr("stats.q1"): data.quantile(0.25),
                tr("stats.q2"): data.median(),
                tr("stats.q3"): data.quantile(0.75),
                tr("stats.max"): data.max(),
                tr("stats.skew"): data.skew(),
                tr("stats.kurt"): data.kurtosis()
            }
            
            for k, v in stats.items():
                if isinstance(v, (float, np.floating)):
                    val_str = f"{v:.6g}"
                else:
                    val_str = str(v)
                html += f"<tr><td><b>{k}</b></td><td>{val_str}</td></tr>"
                
        else:
            stats = {
                tr("stats.count"): data.count(),
                tr("stats.missing"): data.isna().sum(),
                tr("stats.unique"): data.nunique(),
                tr("stats.top"): data.mode().iloc[0] if not data.mode().empty else "N/A",
                tr("stats.freq"): data.value_counts().iloc[0] if not data.value_counts().empty else "N/A"
            }
            
            for k, v in stats.items():
                html += f"<tr><td><b>{k}</b></td><td>{v}</td></tr>"
                
            html += f"</table><br/><h3>{tr('stats.top10')}</h3>"
            html += "<table border='1' cellspacing='0' cellpadding='8' style='border-collapse: collapse; width:100%; max-width:500px;'>"
            html += f"<tr><th>{tr('stats.value')}</th><th>{tr('stats.col_count')}</th></tr>"
            val_counts = data.value_counts().head(10)
            for val, count in val_counts.items():
                html += f"<tr><td>{val}</td><td>{count}</td></tr>"
                
        html += "</table></div>"
        self.browser.setHtml(html)
