"""Theme system for API UI."""

from dataclasses import dataclass

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QPushButton, QLabel


@dataclass
class Theme:
    """Color theme definition."""

    name: str
    # Backgrounds
    bg_primary: str
    bg_secondary: str
    bg_tertiary: str
    bg_elevated: str  # For cards/panels that need subtle lift
    # Text
    fg_primary: str
    fg_secondary: str
    fg_disabled: str
    fg_dim: str  # Very subtle text
    # Accent
    accent: str
    accent_hover: str
    accent_fg: str
    accent_subtle: str  # Subtle accent for backgrounds
    # Semantic
    success: str
    warning: str
    error: str
    # Borders
    border: str
    border_subtle: str  # Even more subtle borders
    border_focus: str

    def generate_stylesheet(self) -> str:
        """Generate Qt stylesheet from theme colors."""
        return f"""
            /* Base */
            QMainWindow, QWidget {{
                background-color: {self.bg_primary};
                color: {self.fg_primary};
                font-family: "Cantarell", "Segoe UI", system-ui, sans-serif;
                font-size: 14px;
            }}

            /* Splitter */
            QSplitter::handle {{
                background-color: {self.border_subtle};
                width: 1px;
                height: 1px;
            }}
            QSplitter::handle:hover {{
                background-color: {self.border};
            }}

            /* Sidebar container */
            QWidget#sidebar {{
                background-color: {self.bg_secondary};
            }}

            /* Lists */
            QListWidget {{
                background-color: transparent;
                border: none;
                outline: none;
                font-size: 14px;
            }}
            QListWidget::item {{
                padding: 6px 8px;
                border-radius: 6px;
                margin: 1px 0;
            }}
            QListWidget::item:hover {{
                background-color: {self.bg_tertiary};
            }}
            QListWidget::item:selected {{
                background-color: {self.accent};
                color: {self.accent_fg};
            }}

            /* Section headers */
            QLabel#sectionTitle {{
                font-size: 12px;
                font-weight: 600;
                color: {self.fg_secondary};
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }}

            /* Inputs */
            QLineEdit, QPlainTextEdit {{
                background-color: {self.bg_tertiary};
                border: 1px solid {self.border_subtle};
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 14px;
                selection-background-color: {self.accent};
            }}
            QLineEdit:focus, QPlainTextEdit:focus {{
                border-color: {self.accent};
            }}
            QLineEdit:disabled, QPlainTextEdit:disabled {{
                color: {self.fg_disabled};
                background-color: {self.bg_secondary};
            }}
            QLineEdit::placeholder, QPlainTextEdit::placeholder {{
                color: {self.fg_dim};
            }}

            /* Combo boxes */
            QComboBox {{
                background-color: {self.bg_tertiary};
                border: 1px solid {self.border_subtle};
                border-radius: 8px;
                padding: 6px 12px;
                min-width: 80px;
                font-size: 14px;
            }}
            QComboBox:hover {{
                border-color: {self.border};
            }}
            QComboBox:focus {{
                border-color: {self.accent};
            }}
            QComboBox::drop-down {{
                border: none;
                padding-right: 8px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {self.bg_elevated};
                border: 1px solid {self.border};
                border-radius: 8px;
                padding: 4px;
                selection-background-color: {self.accent};
            }}

            /* Buttons */
            QPushButton {{
                background-color: {self.bg_tertiary};
                border: 1px solid {self.border_subtle};
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {self.border};
                border-color: {self.border};
            }}
            QPushButton:pressed {{
                background-color: {self.bg_secondary};
            }}
            QPushButton:disabled {{
                color: {self.fg_disabled};
                background-color: {self.bg_secondary};
            }}

            /* Accent/suggested action buttons */
            QPushButton[accent="true"] {{
                background-color: {self.accent};
                color: {self.accent_fg};
                border: none;
                font-weight: 600;
            }}
            QPushButton[accent="true"]:hover {{
                background-color: {self.accent_hover};
            }}
            QPushButton[accent="true"]:pressed {{
                background-color: {self.accent};
            }}
            QPushButton[accent="true"]:disabled {{
                background-color: {self.fg_disabled};
            }}

            /* Flat/icon-only buttons */
            QPushButton[flat="true"] {{
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 4px;
                min-height: 0;
                min-width: 0;
            }}
            QPushButton[flat="true"]:hover {{
                background-color: {self.bg_tertiary};
            }}
            QPushButton[flat="true"]:pressed {{
                background-color: {self.border};
            }}

            /* Destructive/danger buttons */
            QPushButton[destructive="true"] {{
                background-color: transparent;
                color: {self.error};
                border: 1px solid {self.error};
            }}
            QPushButton[destructive="true"]:hover {{
                background-color: {self.error};
                color: {self.accent_fg};
            }}
            QPushButton[destructive="true"]:pressed {{
                background-color: #c73e4a;
            }}

            /* Tab widgets */
            QTabWidget::pane {{
                border: none;
                background-color: transparent;
            }}
            QTabBar {{
                background-color: transparent;
            }}
            QTabBar::tab {{
                background-color: transparent;
                border: none;
                border-bottom: 2px solid transparent;
                padding: 10px 16px;
                margin-right: 8px;
                font-size: 14px;
                font-weight: 500;
                color: {self.fg_secondary};
            }}
            QTabBar::tab:selected {{
                color: {self.fg_primary};
                border-bottom-color: {self.accent};
            }}
            QTabBar::tab:hover:!selected {{
                color: {self.fg_primary};
                background-color: {self.bg_tertiary};
                border-radius: 6px 6px 0 0;
            }}

            /* Labels */
            QLabel {{
                background-color: transparent;
            }}
            QLabel#title {{
                font-size: 16px;
                font-weight: 600;
            }}
            QLabel#subtitle {{
                font-size: 13px;
                color: {self.fg_secondary};
            }}
            QLabel#dimText {{
                color: {self.fg_dim};
            }}
            QLabel#statusLabel {{
                font-size: 14px;
                font-weight: 600;
            }}

            /* Frames/separators */
            QFrame[frameShape="4"] {{
                background-color: {self.border_subtle};
                max-height: 1px;
                margin: 8px 0;
            }}

            /* Dialogs */
            QDialog {{
                background-color: {self.bg_primary};
            }}
            QDialogButtonBox {{
                background-color: transparent;
                dialogbuttonbox-buttons-have-icons: 0;
            }}
            QDialogButtonBox QPushButton {{
                min-width: 80px;
            }}

            /* Message boxes */
            QMessageBox {{
                background-color: {self.bg_primary};
            }}
            QMessageBox QLabel {{
                font-size: 13px;
            }}

            /* Scrollbars */
            QScrollBar:vertical {{
                background-color: transparent;
                width: 8px;
                margin: 4px 2px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {self.border};
                border-radius: 4px;
                min-height: 40px;
            }}
            QScrollBar::handle:vertical:hover {{
                background-color: {self.fg_secondary};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                height: 0;
                background: transparent;
            }}
            QScrollBar:horizontal {{
                background-color: transparent;
                height: 8px;
                margin: 2px 4px;
            }}
            QScrollBar::handle:horizontal {{
                background-color: {self.border};
                border-radius: 4px;
                min-width: 40px;
            }}
            QScrollBar::handle:horizontal:hover {{
                background-color: {self.fg_secondary};
            }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
                width: 0;
                background: transparent;
            }}

            /* Form layouts */
            QFormLayout {{
                spacing: 12px;
            }}
        """


# Adwaita Dark with purple accent
ADWAITA_DARK = Theme(
    name="Adwaita Dark",
    bg_primary="#1e1e1e",
    bg_secondary="#262626",
    bg_tertiary="#333333",
    bg_elevated="#3a3a3a",
    fg_primary="#ffffff",
    fg_secondary="#9a9996",
    fg_disabled="#636363",
    fg_dim="#707070",
    accent="#9141ac",
    accent_hover="#a855c4",
    accent_fg="#ffffff",
    accent_subtle="#3d2847",
    success="#33d17a",
    warning="#f6d32d",
    error="#e74856",
    border="#404040",
    border_subtle="#333333",
    border_focus="#9141ac",
)


def icon(name: str) -> QIcon:
    """Get system theme icon."""
    return QIcon.fromTheme(name)


def create_icon_button(icon_name: str, tooltip: str, size: int = 28) -> QPushButton:
    """Create a flat icon-only button with proper sizing."""
    btn = QPushButton()
    btn.setIcon(icon(icon_name))
    btn.setIconSize(QSize(16, 16))
    btn.setFixedSize(size, size)
    btn.setProperty("flat", True)
    btn.setToolTip(tooltip)
    btn.setCursor(Qt.PointingHandCursor)
    return btn


def create_section_title(text: str) -> QLabel:
    """Create a styled section title label."""
    label = QLabel(text)
    label.setObjectName("sectionTitle")
    return label


def create_title_label(text: str) -> QLabel:
    """Create a styled title label."""
    label = QLabel(text)
    label.setObjectName("title")
    return label


def create_subtitle_label(text: str) -> QLabel:
    """Create a styled subtitle label."""
    label = QLabel(text)
    label.setObjectName("subtitle")
    return label
