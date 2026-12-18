import os
import shutil
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QListWidget, 
                             QPushButton, QFileDialog, QMessageBox, QLabel)
from PyQt6.QtCore import Qt
from utils.config import get_templates_dir
from utils.i18n import tr

class TemplateCenterDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("tpl.title"))
        self.resize(500, 400)
        self.templates_dir = get_templates_dir()
        
        self.setup_ui()
        self.load_templates()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        lbl = QLabel(tr("tpl.manage"))
        layout.addWidget(lbl)
        
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)
        
        btn_layout = QHBoxLayout()
        
        self.btn_add = QPushButton(tr("tpl.add"))
        self.btn_add.clicked.connect(self.add_template)
        
        self.btn_remove = QPushButton(tr("tpl.remove"))
        self.btn_remove.clicked.connect(self.remove_template)
        
        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_remove)
        btn_layout.addStretch()
        
        self.btn_close = QPushButton(tr("common.close"))
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)
        
        layout.addLayout(btn_layout)
        
    def load_templates(self):
        self.list_widget.clear()
        for f in os.listdir(self.templates_dir):
            if f.endswith('.pptx'):
                self.list_widget.addItem(f)
                
    def add_template(self):
        file_path, _ = QFileDialog.getOpenFileName(self, tr("tpl.select_file"), "", "PowerPoint Files (*.pptx)")
        if file_path:
            filename = os.path.basename(file_path)
            dest_path = os.path.join(self.templates_dir, filename)
            
            if os.path.exists(dest_path):
                QMessageBox.warning(self, tr("common.warning"), tr("tpl.exists", name=filename))
                return
                
            try:
                shutil.copy2(file_path, dest_path)
                self.load_templates()
                QMessageBox.information(self, tr("common.success"), tr("tpl.added", name=filename))
            except Exception as e:
                QMessageBox.critical(self, tr("common.error"), tr("tpl.copy_err", err=str(e)))
                
    def remove_template(self):
        selected = self.list_widget.currentItem()
        if not selected:
            return
            
        filename = selected.text()
        
        if filename == 'GlobalRD_Template.pptx':
            reply = QMessageBox.question(self, tr("tpl.confirm"), tr("tpl.remove_default"), 
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.No:
                return
                
        filepath = os.path.join(self.templates_dir, filename)
        try:
            os.remove(filepath)
            self.load_templates()
        except Exception as e:
            QMessageBox.critical(self, tr("common.error"), tr("tpl.remove_err", err=str(e)))
