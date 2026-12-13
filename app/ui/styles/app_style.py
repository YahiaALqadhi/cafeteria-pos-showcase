from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from app.config.settings import (
    MIN_TOUCH_TARGET_SIZE,
)


# ------------------------------------------------------------------
# Application visual constants
# ------------------------------------------------------------------

FONT_FAMILY = "Segoe UI"

FONT_SIZE_NORMAL = 11
FONT_SIZE_SMALL = 10
FONT_SIZE_LARGE = 14
FONT_SIZE_TITLE = 20

BORDER_RADIUS = 8

COLOR_BACKGROUND = "#F5F7FA"
COLOR_SURFACE = "#FFFFFF"
COLOR_SURFACE_ALT = "#F0F3F7"

COLOR_PRIMARY = "#1565C0"
COLOR_PRIMARY_HOVER = "#0D5AA7"
COLOR_PRIMARY_PRESSED = "#0A4D91"

COLOR_SUCCESS = "#2E7D32"
COLOR_SUCCESS_HOVER = "#256628"

COLOR_DANGER = "#C62828"
COLOR_DANGER_HOVER = "#A91F1F"

COLOR_WARNING = "#ED6C02"

COLOR_TEXT = "#1F2937"
COLOR_TEXT_SECONDARY = "#5F6B7A"
COLOR_TEXT_DISABLED = "#9CA3AF"

COLOR_BORDER = "#D6DCE5"
COLOR_BORDER_FOCUS = "#1565C0"

COLOR_SELECTION = "#D9EAFB"


def build_application_stylesheet() -> str:
    """
    Build the global Qt Style Sheet used by the application.

    The style is designed for:
    - Arabic RTL interfaces,
    - desktop mouse usage,
    - keyboard usage,
    - touch screens,
    - minimum 48px touch targets.
    """

    touch_size = MIN_TOUCH_TARGET_SIZE

    return f"""
    /* ============================================================
       GENERAL
       ============================================================ */

    QWidget {{
        background-color: {COLOR_BACKGROUND};
        color: {COLOR_TEXT};
        font-family: "{FONT_FAMILY}";
        font-size: {FONT_SIZE_NORMAL}pt;
    }}


    /* ============================================================
       LABELS
       ============================================================ */

    QLabel {{
        background-color: transparent;
        color: {COLOR_TEXT};
    }}

    QLabel#titleLabel {{
        font-size: {FONT_SIZE_TITLE}pt;
        font-weight: 700;
        color: {COLOR_TEXT};
    }}

    QLabel#sectionTitleLabel {{
        font-size: {FONT_SIZE_LARGE}pt;
        font-weight: 700;
        color: {COLOR_TEXT};
    }}

    QLabel#secondaryLabel {{
        color: {COLOR_TEXT_SECONDARY};
    }}

    QLabel#errorLabel {{
        color: {COLOR_DANGER};
        font-weight: 600;
    }}

    QLabel#successLabel {{
        color: {COLOR_SUCCESS};
        font-weight: 600;
    }}


    /* ============================================================
       PUSH BUTTONS
       ============================================================ */

    QPushButton {{
        min-height: {touch_size}px;
        padding: 6px 16px;

        border: 1px solid {COLOR_BORDER};
        border-radius: {BORDER_RADIUS}px;

        background-color: {COLOR_SURFACE};
        color: {COLOR_TEXT};

        font-weight: 600;
    }}

    QPushButton:hover {{
        background-color: {COLOR_SURFACE_ALT};
    }}

    QPushButton:pressed {{
        background-color: {COLOR_SELECTION};
    }}

    QPushButton:focus {{
        border: 2px solid {COLOR_BORDER_FOCUS};
    }}

    QPushButton:disabled {{
        background-color: {COLOR_SURFACE_ALT};
        color: {COLOR_TEXT_DISABLED};
        border-color: {COLOR_BORDER};
    }}


    /* ------------------------------------------------------------
       Primary button
       ------------------------------------------------------------ */

    QPushButton#primaryButton {{
        background-color: {COLOR_PRIMARY};
        color: white;
        border: none;
    }}

    QPushButton#primaryButton:hover {{
        background-color: {COLOR_PRIMARY_HOVER};
    }}

    QPushButton#primaryButton:pressed {{
        background-color: {COLOR_PRIMARY_PRESSED};
    }}


    /* ------------------------------------------------------------
       Success button
       ------------------------------------------------------------ */

    QPushButton#successButton {{
        background-color: {COLOR_SUCCESS};
        color: white;
        border: none;
    }}

    QPushButton#successButton:hover {{
        background-color: {COLOR_SUCCESS_HOVER};
    }}


    /* ------------------------------------------------------------
       Danger button
       ------------------------------------------------------------ */

    QPushButton#dangerButton {{
        background-color: {COLOR_DANGER};
        color: white;
        border: none;
    }}

    QPushButton#dangerButton:hover {{
        background-color: {COLOR_DANGER_HOVER};
    }}


    /* ============================================================
       TOUCH / POS BUTTONS
       ============================================================ */

    QPushButton#posProductButton {{
        min-height: 90px;
        min-width: 120px;

        padding: 10px;

        background-color: {COLOR_SURFACE};
        border: 1px solid {COLOR_BORDER};
        border-radius: 12px;

        font-size: 12pt;
        font-weight: 700;
    }}

    QPushButton#posProductButton:hover {{
        border: 2px solid {COLOR_PRIMARY};
        background-color: {COLOR_SELECTION};
    }}

    QPushButton#posProductButton:pressed {{
        background-color: {COLOR_SELECTION};
    }}


    QPushButton#categoryButton {{
        min-height: 56px;
        padding: 8px 18px;

        background-color: {COLOR_SURFACE};
        border: 1px solid {COLOR_BORDER};
        border-radius: 10px;

        font-weight: 700;
    }}

    QPushButton#categoryButton:checked {{
        background-color: {COLOR_PRIMARY};
        color: white;
        border: none;
    }}


    QPushButton#quantityButton {{
        min-width: 52px;
        min-height: 52px;

        padding: 0px;

        font-size: 18pt;
        font-weight: 700;

        background-color: {COLOR_SURFACE};
        border: 1px solid {COLOR_BORDER};
        border-radius: 8px;
    }}


    /* ============================================================
       TEXT INPUTS
       ============================================================ */

    QLineEdit,
    QSpinBox,
    QDoubleSpinBox,
    QComboBox,
    QDateEdit {{
        min-height: {touch_size}px;

        padding: 4px 10px;

        background-color: {COLOR_SURFACE};
        color: {COLOR_TEXT};

        border: 1px solid {COLOR_BORDER};
        border-radius: {BORDER_RADIUS}px;

        selection-background-color: {COLOR_PRIMARY};
        selection-color: white;
    }}

    QLineEdit:focus,
    QSpinBox:focus,
    QDoubleSpinBox:focus,
    QComboBox:focus,
    QDateEdit:focus {{
        border: 2px solid {COLOR_BORDER_FOCUS};
    }}

    QLineEdit:disabled,
    QSpinBox:disabled,
    QDoubleSpinBox:disabled,
    QComboBox:disabled,
    QDateEdit:disabled {{
        background-color: {COLOR_SURFACE_ALT};
        color: {COLOR_TEXT_DISABLED};
    }}


    /* ============================================================
       COMBO BOX
       ============================================================ */

    QComboBox {{
        padding-left: 10px;
        padding-right: 10px;
    }}

    QComboBox QAbstractItemView {{
        background-color: {COLOR_SURFACE};
        color: {COLOR_TEXT};

        border: 1px solid {COLOR_BORDER};

        selection-background-color: {COLOR_SELECTION};
        selection-color: {COLOR_TEXT};

        outline: none;
    }}


    /* ============================================================
       TABLES
       ============================================================ */

    QTableWidget,
    QTableView {{
        background-color: {COLOR_SURFACE};
        alternate-background-color: {COLOR_SURFACE_ALT};

        border: 1px solid {COLOR_BORDER};
        border-radius: {BORDER_RADIUS}px;

        gridline-color: {COLOR_BORDER};

        selection-background-color: {COLOR_SELECTION};
        selection-color: {COLOR_TEXT};

        outline: none;
    }}

    QTableWidget::item,
    QTableView::item {{
        padding: 8px;
    }}

    QTableWidget::item:selected,
    QTableView::item:selected {{
        background-color: {COLOR_SELECTION};
        color: {COLOR_TEXT};
    }}

    QHeaderView::section {{
        min-height: 42px;

        padding: 8px;

        background-color: {COLOR_SURFACE_ALT};
        color: {COLOR_TEXT};

        border: none;
        border-bottom: 1px solid {COLOR_BORDER};

        font-weight: 700;
    }}


    /* ============================================================
       LISTS
       ============================================================ */

    QListWidget {{
        background-color: {COLOR_SURFACE};

        border: 1px solid {COLOR_BORDER};
        border-radius: {BORDER_RADIUS}px;

        outline: none;
    }}

    QListWidget::item {{
        min-height: {touch_size}px;
        padding: 6px 10px;
    }}

    QListWidget::item:selected {{
        background-color: {COLOR_SELECTION};
        color: {COLOR_TEXT};
    }}


    /* ============================================================
       GROUP BOXES
       ============================================================ */

    QGroupBox {{
        margin-top: 16px;

        padding: 14px;

        background-color: {COLOR_SURFACE};

        border: 1px solid {COLOR_BORDER};
        border-radius: 10px;

        font-weight: 700;
    }}

    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top right;

        padding: 0px 8px;
    }}


    /* ============================================================
       FRAMES / CARDS
       ============================================================ */

    QFrame#card {{
        background-color: {COLOR_SURFACE};

        border: 1px solid {COLOR_BORDER};
        border-radius: 12px;
    }}

    QFrame#summaryCard {{
        background-color: {COLOR_SURFACE};

        border: 1px solid {COLOR_BORDER};
        border-radius: 12px;
    }}


    /* ============================================================
       SCROLL AREA
       ============================================================ */

    QScrollArea {{
        border: none;
        background-color: transparent;
    }}

    QScrollArea > QWidget > QWidget {{
        background-color: transparent;
    }}


    /* ============================================================
       SCROLL BARS
       Larger handles help touchscreen users.
       ============================================================ */

    QScrollBar:vertical {{
        width: 18px;
        background-color: {COLOR_SURFACE_ALT};
        margin: 0px;
    }}

    QScrollBar::handle:vertical {{
        min-height: 48px;

        background-color: #B8C1CC;
        border-radius: 8px;
    }}

    QScrollBar::handle:vertical:hover {{
        background-color: #9EA9B6;
    }}

    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {{
        height: 0px;
    }}


    QScrollBar:horizontal {{
        height: 18px;
        background-color: {COLOR_SURFACE_ALT};
        margin: 0px;
    }}

    QScrollBar::handle:horizontal {{
        min-width: 48px;

        background-color: #B8C1CC;
        border-radius: 8px;
    }}

    QScrollBar::handle:horizontal:hover {{
        background-color: #9EA9B6;
    }}

    QScrollBar::add-line:horizontal,
    QScrollBar::sub-line:horizontal {{
        width: 0px;
    }}


    /* ============================================================
       TABS
       ============================================================ */

    QTabWidget::pane {{
        border: 1px solid {COLOR_BORDER};
        background-color: {COLOR_SURFACE};
    }}

    QTabBar::tab {{
        min-height: {touch_size}px;

        padding: 8px 18px;

        background-color: {COLOR_SURFACE_ALT};
        color: {COLOR_TEXT};

        border: 1px solid {COLOR_BORDER};
    }}

    QTabBar::tab:selected {{
        background-color: {COLOR_PRIMARY};
        color: white;
    }}


    /* ============================================================
       CHECKBOXES
       ============================================================ */

    QCheckBox {{
        spacing: 10px;
        min-height: {touch_size}px;
    }}

    QCheckBox::indicator {{
        width: 24px;
        height: 24px;
    }}


    /* ============================================================
       TOOL TIPS
       ============================================================ */

    QToolTip {{
        background-color: {COLOR_TEXT};
        color: white;

        border: none;
        padding: 6px;
    }}
    """


def apply_application_style(
    application: QApplication,
) -> None:
    """
    Apply the global font and stylesheet to the application.
    """

    font = QFont(
        FONT_FAMILY,
        FONT_SIZE_NORMAL,
    )

    application.setFont(
        font
    )

    application.setStyleSheet(
        build_application_stylesheet()
    )