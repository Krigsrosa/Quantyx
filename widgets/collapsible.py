"""Small reusable collapsible section widget (header button + content form)."""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QToolButton, QFormLayout, QSizePolicy


class CollapsibleSection(QWidget):
    toggled = pyqtSignal(bool)

    def __init__(self, title, parent=None, expanded=False):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 2, 0, 2)
        outer.setSpacing(2)

        self.header = QToolButton()
        self.header.setText(title)
        self.header.setCheckable(True)
        self.header.setChecked(expanded)
        self.header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.header.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)
        font = self.header.font()
        font.setBold(True)
        self.header.setFont(font)
        self.header.setAutoRaise(True)
        self.header.setStyleSheet(
            "QToolButton { border: none; text-align: left; padding: 3px; background: transparent; color: palette(window-text); }"
        )
        self.header.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.header.toggled.connect(self._on_toggled)
        outer.addWidget(self.header)

        self.content = QWidget()
        self.form = QFormLayout(self.content)
        self.form.setContentsMargins(12, 0, 0, 4)
        self.content.setVisible(expanded)
        outer.addWidget(self.content)

    def _on_toggled(self, checked):
        self.header.setArrowType(Qt.ArrowType.DownArrow if checked else Qt.ArrowType.RightArrow)
        self.content.setVisible(checked)
        self.toggled.emit(checked)

    def set_expanded(self, expanded):
        self.header.setChecked(expanded)

    def is_expanded(self):
        return self.header.isChecked()

    def set_title(self, title: str):
        self.header.setText(title)
