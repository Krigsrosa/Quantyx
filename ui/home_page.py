"""Welcome / Home Page with modern hub cards, quick actions, dynamic theming, and i18n."""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QCursor
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QSizePolicy,
)

from ui.home_icons import make_hub_icon
from utils.i18n import tr
from utils.theme_manager import ThemeManager
from utils.version import __version__


class HubCard(QFrame):
    """Clickable rounded card with a vector icon, title, and short description."""

    clicked = pyqtSignal(str)

    def __init__(self, hub_id: str, accent: str, parent=None):
        super().__init__(parent)
        self.hub_id = hub_id
        self.accent = accent
        self.setObjectName("HubCard")
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setMinimumHeight(118)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(18)

        self.lbl_icon = QLabel()
        self.lbl_icon.setFixedSize(64, 64)
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.lbl_icon)

        text_box = QVBoxLayout()
        text_box.setSpacing(4)
        text_box.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self.lbl_title = QLabel()
        self.lbl_title.setObjectName("HubCardTitle")
        self.lbl_title.setWordWrap(True)
        text_box.addWidget(self.lbl_title)

        self.lbl_desc = QLabel()
        self.lbl_desc.setObjectName("HubCardDesc")
        self.lbl_desc.setWordWrap(True)
        text_box.addWidget(self.lbl_desc)

        lay.addLayout(text_box, stretch=1)

    def set_content(self, title: str, desc: str):
        self.lbl_title.setText(title)
        self.lbl_desc.setText(desc)

    def apply_theme(self, is_dark: bool):
        self.lbl_icon.setPixmap(make_hub_icon(self.hub_id, self.accent, size=64, is_dark=is_dark))
        if is_dark:
            bg = "#2b2d30"
            hover_bg = "#32353a"
            border = "#3e4247"
            title_col = "#f1f5f9"
            desc_col = "#a8b3c2"
        else:
            bg = "#ffffff"
            hover_bg = "#f8fbff"
            border = "#dbe2ea"
            title_col = "#1e293b"
            desc_col = "#64748b"

        self.setStyleSheet(f"""
            QFrame#HubCard {{
                background-color: {bg};
                border: 1.5px solid {border};
                border-radius: 14px;
            }}
            QFrame#HubCard:hover {{
                background-color: {hover_bg};
                border: 1.8px solid {self.accent};
            }}
            QLabel#HubCardTitle {{
                color: {title_col};
                font-size: 15px;
                font-weight: bold;
                background: transparent;
                border: none;
            }}
            QLabel#HubCardDesc {{
                color: {desc_col};
                font-size: 12px;
                background: transparent;
                border: none;
            }}
        """)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.pos()):
            self.clicked.emit(self.hub_id)
        super().mouseReleaseEvent(event)


class HomePageWidget(QWidget):
    """Landing Welcome Page displaying all Quantyx hubs, quick data actions, and Help."""

    hub_selected = pyqtSignal(str)  # plots | ml | preprocessing | optimization | pivot | help
    load_data_requested = pyqtSignal()
    sql_requested = pyqtSignal()
    open_project_requested = pyqtSignal()

    HUB_SPECS = (
        ("plots", "#3498db"),
        ("ml", "#8e44ad"),
        ("preprocessing", "#16a085"),
        ("optimization", "#e67e22"),
        ("pivot", "#0984e3"),
        ("help", "#5c768d"),
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("HomePageRoot")
        self.cards: dict[str, HubCard] = {}
        self._build_ui()
        self.retranslate_ui()
        self.apply_theme(ThemeManager.is_dark())

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setObjectName("HomeScroll")

        container = QWidget()
        container.setObjectName("HomeContainer")
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(36, 36, 36, 36)
        c_lay.setSpacing(18)
        c_lay.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)

        # Inner fixed-max-width wrapper for balanced wide-screen appearance
        self.wrapper = QWidget()
        self.wrapper.setMaximumWidth(960)
        w_lay = QVBoxLayout(self.wrapper)
        w_lay.setContentsMargins(0, 0, 0, 0)
        w_lay.setSpacing(12)

        # Header
        self.lbl_welcome = QLabel()
        self.lbl_welcome.setObjectName("HomeTitle")
        self.lbl_welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        w_lay.addWidget(self.lbl_welcome)

        self.lbl_subtitle = QLabel()
        self.lbl_subtitle.setObjectName("HomeSubtitle")
        self.lbl_subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_subtitle.setWordWrap(True)
        w_lay.addWidget(self.lbl_subtitle)

        self.lbl_version = QLabel(f"v{__version__}")
        self.lbl_version.setObjectName("HomeVersion")
        self.lbl_version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        w_lay.addWidget(self.lbl_version)

        w_lay.addSpacing(6)

        # Quick Actions Row
        qa_row = QHBoxLayout()
        qa_row.setSpacing(12)
        qa_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_load = QPushButton()
        self.btn_load.setObjectName("HomeQuickBtnPrimary")
        self.btn_load.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_load.clicked.connect(self.load_data_requested.emit)
        qa_row.addWidget(self.btn_load)

        self.btn_sql = QPushButton()
        self.btn_sql.setObjectName("HomeQuickBtn")
        self.btn_sql.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_sql.clicked.connect(self.sql_requested.emit)
        qa_row.addWidget(self.btn_sql)

        self.btn_project = QPushButton()
        self.btn_project.setObjectName("HomeQuickBtn")
        self.btn_project.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_project.clicked.connect(self.open_project_requested.emit)
        qa_row.addWidget(self.btn_project)

        w_lay.addLayout(qa_row)
        w_lay.addSpacing(14)

        # 2x3 Hub Cards Grid
        grid = QGridLayout()
        grid.setHorizontalSpacing(22)
        grid.setVerticalSpacing(20)
        for idx, (hub_id, accent) in enumerate(self.HUB_SPECS):
            card = HubCard(hub_id, accent)
            card.clicked.connect(self.hub_selected.emit)
            self.cards[hub_id] = card
            grid.addWidget(card, idx // 2, idx % 2)
        w_lay.addLayout(grid)

        c_lay.addWidget(self.wrapper)
        c_lay.addStretch()
        scroll.setWidget(container)
        outer.addWidget(scroll)

    def retranslate_ui(self):
        self.lbl_welcome.setText(tr("home.welcome"))
        self.lbl_subtitle.setText(tr("home.subtitle"))
        self.btn_load.setText(tr("home.btn.load"))
        self.btn_sql.setText(tr("home.btn.sql"))
        self.btn_project.setText(tr("home.btn.project"))
        for hub_id, _accent in self.HUB_SPECS:
            self.cards[hub_id].set_content(
                tr(f"home.card.{hub_id}.title"),
                tr(f"home.card.{hub_id}.desc"),
            )

    def apply_theme(self, is_dark: bool):
        if is_dark:
            page_bg = "#1e1f22"
            title_col = "#f8fafc"
            sub_col = "#94a3b8"
            ver_col = "#64748b"
            qbtn_bg = "#2b2d30"
            qbtn_hover = "#35383d"
            qbtn_fg = "#e2e8f0"
            qbtn_border = "#444950"
        else:
            page_bg = "#f4f6f9"
            title_col = "#0f172a"
            sub_col = "#475569"
            ver_col = "#94a3b8"
            qbtn_bg = "#ffffff"
            qbtn_hover = "#eef3f8"
            qbtn_fg = "#1e293b"
            qbtn_border = "#cbd5e1"

        self.setStyleSheet(f"""
            QWidget#HomePageRoot, QScrollArea#HomeScroll, QWidget#HomeContainer {{
                background-color: {page_bg};
            }}
            QLabel#HomeTitle {{
                color: {title_col};
                font-size: 30px;
                font-weight: bold;
            }}
            QLabel#HomeSubtitle {{
                color: {sub_col};
                font-size: 13px;
            }}
            QLabel#HomeVersion {{
                color: {ver_col};
                font-size: 11px;
                font-weight: bold;
            }}
            QPushButton#HomeQuickBtnPrimary {{
                background-color: #2980b9;
                color: #ffffff;
                border: none;
                border-radius: 8px;
                padding: 8px 18px;
                font-size: 13px;
                font-weight: bold;
            }}
            QPushButton#HomeQuickBtnPrimary:hover {{
                background-color: #3498db;
            }}
            QPushButton#HomeQuickBtn {{
                background-color: {qbtn_bg};
                color: {qbtn_fg};
                border: 1px solid {qbtn_border};
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton#HomeQuickBtn:hover {{
                background-color: {qbtn_hover};
                border-color: #3498db;
            }}
        """)
        for card in self.cards.values():
            card.apply_theme(is_dark)
