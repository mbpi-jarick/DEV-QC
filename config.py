import os

# --- CONFIGURATION ---
DB_CONFIG = {
    "host": "192.168.1.13",
    "port": 5432,
    "dbname": "dbmbpi",
    "user": "postgres",
    "password": "mbpi"
}

# Network Paths
DBF_PATH = r'\\system-server\SYSTEM-NEW-OLD'
CUSTOMER_DBF_PATH = os.path.join(DBF_PATH, 'tbl_customer01.dbf')
PRODUCTION_DBF_PATH = os.path.join(DBF_PATH, 'tbl_prod01.dbf')

from PyQt6.QtGui import QIcon, QColor
from PyQt6.QtCore import QSize
import qtawesome as fa


class AppStyles:
    """A class to hold all the stylesheet strings for the application."""
    PRIMARY_ACCENT_COLOR = "#3a506b"
    PRIMARY_ACCENT_HOVER = "#0056b3"
    DESTRUCTIVE_COLOR = "#dc3545"
    DESTRUCTIVE_COLOR_HOVER = "#c82333"
    DARK_MENU_BASE = "#212529"
    DARK_MENU_SECONDARY = "#343a40"
    TABLE_SELECTION_COLOR = "#3a506b"
    DARK_TEXT_COLOR = "#000000"
    LIGHT_TEXT_COLOR = "#333333"
    SIDE_MENU_GRADIENT = f"qlineargredient(x1:0, y1:0, x2:1, y2:1, stop:0 {DARK_MENU_BASE}, stop:1 {DARK_MENU_SECONDARY});"
    SIDE_MENU_ACTIVE_COLOR = PRIMARY_ACCENT_COLOR
    LIGHT_LOGIN_BG = "#ffffff"
    LIGHT_INPUT_BG = "#f8f8f8"
    LOGIN_ICON_COLOR = "#3a506b"

    LOGIN_STYLESHEET = f"""
        #LoginWindow, #FormFrame {{ background-color: {LIGHT_LOGIN_BG}; }}
        QWidget {{ font-family: "Segoe UI"; font-size: 11pt; color: {LIGHT_TEXT_COLOR}; }}
        #LoginTitle {{ font-size: 20pt; font-weight: bold; color: #3a506b; }}
        #InputFrame {{ background-color: {LIGHT_INPUT_BG}; border: 1px solid #d1d9e6; border-radius: 8px; padding: 5px; }}
        #InputFrame:focus-within {{ border: 2px solid {PRIMARY_ACCENT_COLOR}; }}
        QLineEdit {{ border: none; background-color: transparent; padding: 8px; font-size: 11pt; color: {LIGHT_TEXT_COLOR}; }}
        #InputFrame QLabel {{ color: {LOGIN_ICON_COLOR}; }}
        QPushButton#PrimaryButton {{
            background-color: #3a506b; color: #fff; border-radius: 8px;
            padding: 12px; font-weight: bold; font-size: 12pt; border: none;
        }}
        QPushButton#PrimaryButton:hover {{ background-color: {PRIMARY_ACCENT_HOVER}; }}
        #StatusLabel {{ color: {DESTRUCTIVE_COLOR}; font-size: 9pt; font-weight: bold; }}
    """

    @staticmethod
    def get_main_stylesheet(font_size_pt: int = 9):
        return f"""
        QMainWindow, QStackedWidget > QWidget {{ background-color: #f4f7fc; }}
        QWidget {{
            font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
            font-size: {font_size_pt}pt;
            color: {AppStyles.LIGHT_TEXT_COLOR};
        }}

        /* --- SIDE MENU: DARK GRAY --- */
        QWidget#SideMenu {{
             background-color: #212529; /* Dark Gray */
             color: {AppStyles.LIGHT_LOGIN_BG}; 
        }}
        #SideMenu QLabel {{ color: {AppStyles.LIGHT_LOGIN_BG}; background: transparent; }}
        #SideMenu QPushButton {{
            background-color: transparent; color: {AppStyles.LIGHT_LOGIN_BG};
            border: none; padding: 10px 10px 10px 20px; text-align: left;
            font-size: {font_size_pt}pt; font-weight: normal; border-radius: 6px;
        }}
        #SideMenu QPushButton:hover {{ background-color: rgba(255, 255, 255, 0.1); }}
        #SideMenu QPushButton:checked {{
            background-color: {AppStyles.SIDE_MENU_ACTIVE_COLOR};
            font-weight: bold; color: white;
        }}

        #HeaderBar {{ background-color: #ffffff; border-bottom: 1px solid #e0e5eb; }}
        #HeaderBar QLabel {{ color: {AppStyles.LIGHT_TEXT_COLOR}; font-size: 9pt; }}
        #HeaderBar QPushButton {{
            background-color: transparent; color: {AppStyles.LIGHT_TEXT_COLOR};
            border: none; padding: 4px 10px; text-align: center;
            font-size: 9pt; border-radius: 4px;
        }}
        #HeaderBar QPushButton:hover {{ background-color: #f0f0f0; }}

        QFrame#Card, QGroupBox {{
            border: 1px solid #e0e5eb; border-radius: 8px;
            margin-top: 10px; background-color: #ffffff;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin; subcontrol-position: top left;
            padding: 2px 10px; background-color: #f4f7fc;
            border: 1px solid #e0e5eb; border-bottom: 1px solid #ffffff;
            border-top-left-radius: 8px; border-top-right-radius: 8px;
            font-weight: bold; color: #4f4f4f;
        }}
        QLineEdit, QComboBox, QDateEdit, QDateTimeEdit, QTextEdit {{
            border: 1px solid #d1d9e6; padding: 8px; border-radius: 5px;
            background-color: #ffffff;
        }}
        QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus {{
            border: 1px solid {AppStyles.PRIMARY_ACCENT_COLOR};
        }}
        QLineEdit[readOnly="true"], QLineEdit:disabled {{ background-color: #eff2f7; color: #6c757d; }}

        QPushButton {{
            border: 1px solid #d1d9e6; padding: 8px 15px; border-radius: 6px;
            font-weight: bold; color: #333; background-color: #ffffff;
        }}
        QPushButton:hover {{ background-color: #f0f3f8; border-color: #c0c0c0; }}

        QPushButton#PrimaryButton {{
            color: white; border: none;
            background-color: {AppStyles.PRIMARY_ACCENT_COLOR};
        }}
        QPushButton#PrimaryButton:hover {{ background-color: {AppStyles.PRIMARY_ACCENT_HOVER}; }}

        QPushButton#Danger {{
            color: white; border: none;
            background-color: {AppStyles.DESTRUCTIVE_COLOR};
        }}
        QPushButton#Danger:hover {{ background-color: {AppStyles.DESTRUCTIVE_COLOR_HOVER}; }}

        /* --- TABLE STYLES: NO FOCUS LINES, LIGHT GRID --- */
        QTableWidget {{ 
            border: none; 
            background-color: #ffffff; 
            selection-behavior: SelectRows;
            gridline-color: #f0f0f0; 
            outline: 0; 
        }}
        QTableWidget::item {{ 
            border-bottom: 1px solid #f8f9fa; 
            padding: 10px; 
            border: none; 
        }}
        QTableWidget::item:selected {{
            background-color: {AppStyles.TABLE_SELECTION_COLOR};
            color: white;
        }}
        QTableWidget::item:focus {{
            outline: none; 
            border: none;
        }}
        QHeaderView::section {{
            background-color: #ffffff; color: #6c757d; padding: 8px;
            border: none; border-bottom: 2px solid #e0e5eb; font-weight: bold;
        }}
        /* ------------------------------------------------ */

        QTabWidget::pane {{ border: 1px solid #e0e5eb; border-radius: 8px; background-color: #ffffff; padding: 10px; margin-top: -1px; }}
        QTabBar::tab {{
            background-color: #e9eff7; color: #6c757d; padding: 10px 25px;
            border-top-left-radius: 8px; border-top-right-radius: 8px;
            border: 1px solid #e0e5eb; border-bottom: none; margin-right: 4px; font-weight: bold;
        }}
        QTabBar::tab:selected {{ color: {AppStyles.PRIMARY_ACCENT_COLOR}; background-color: #ffffff; border-bottom-color: #ffffff; margin-bottom: -1px; }}

        QStatusBar {{ background: {AppStyles.SIDE_MENU_GRADIENT}; color: {AppStyles.DARK_TEXT_COLOR}; }}
        QStatusBar QLabel {{ color: {AppStyles.DARK_TEXT_COLOR}; background: transparent; }}
        """


class IconProvider:
    APP_ICON = 'fa5s.vial'
    WINDOW_ICON = 'fa5s.check-double'
    LOGIN_FORM_ICON = 'fa5s.swatchbook'
    MENU_TOGGLE = 'fa5s.bars'
    MAXIMIZE = 'fa5s.expand-arrows-alt'
    RESTORE = 'fa5s.compress-arrows-alt'
    DATABASE = 'fa5s.database'
    DESKTOP = 'fa5s.desktop'
    CLOCK = 'fa5s.clock'
    USERNAME = 'fa5s.user'
    PASSWORD = 'fa5s.lock'
    USER_PROFILE = 'fa5s.user-circle'
    USER_MANAGEMENT = 'fa5s.users-cog'
    LOGOUT = 'fa5s.sign-out-alt'
    EXIT = 'fa5s.power-off'
    QC_DATA = 'fa5s.database'
    QC_ENTRY = 'fa5s.edit'
    QC_ENDORSEMENTS = 'fa5s.file-signature'
    CORRECTIVE_ACTIONS = 'fa5s.clipboard-check'
    ANALYTICS = 'fa5s.chart-pie'
    CUSTOMER_RETURNS = 'fa5s.undo'
    AUDIT_TRAIL = 'fa5s.history'
    SUCCESS = 'fa5s.check-circle'
    ERROR = 'fa5s.times-circle'

    @staticmethod
    def get_icon(icon_name: str, color: str = "#333333") -> QIcon:
        return fa.icon(icon_name, color=color)

    @staticmethod
    def get_pixmap(icon_name: str, color: str, size: QSize) -> QIcon:
        return fa.icon(icon_name, color=color).pixmap(size)