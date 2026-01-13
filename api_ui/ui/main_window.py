"""Main window for API UI."""

import sqlite3
from typing import Optional

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QListWidget, QListWidgetItem, QTabWidget,
    QLabel, QPushButton, QLineEdit, QComboBox, QPlainTextEdit,
    QFrame, QStackedWidget, QDialog, QDialogButtonBox,
    QFormLayout, QMessageBox
)

from ..models import Project, SavedRequest, SessionHistoryEntry
from ..database import (
    get_all_projects, save_project, delete_project,
    get_requests_by_project, save_request
)
from ..http_client import HttpClient
from .syntax import JsonHighlighter


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self, conn: sqlite3.Connection):
        super().__init__()
        self.conn = conn
        self.http_client = HttpClient()
        self.current_project: Optional[Project] = None
        self.session_history: list[SessionHistoryEntry] = []

        self.setWindowTitle("API UI")
        self.resize(1200, 800)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)

        # Main splitter
        self.splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(self.splitter)

        # Create sidebar
        self.sidebar = self._create_sidebar()
        self.splitter.addWidget(self.sidebar)

        # Create main content (placeholder initially)
        self.main_content = self._create_placeholder()
        self.splitter.addWidget(self.main_content)

        # Set splitter sizes
        self.splitter.setSizes([280, 920])

        # Load projects
        self._refresh_projects()

    def _create_sidebar(self) -> QWidget:
        """Create the sidebar with projects, requests, and history."""
        sidebar = QWidget()
        sidebar.setFixedWidth(280)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Projects section
        projects_header = QHBoxLayout()
        projects_label = QLabel("Projects")
        projects_label.setStyleSheet("font-weight: bold; padding: 8px;")
        projects_header.addWidget(projects_label)
        projects_header.addStretch()
        add_project_btn = QPushButton("+")
        add_project_btn.setFixedSize(28, 28)
        add_project_btn.clicked.connect(self._on_add_project)
        projects_header.addWidget(add_project_btn)
        layout.addLayout(projects_header)

        self.projects_list = QListWidget()
        self.projects_list.currentItemChanged.connect(self._on_project_selected)
        layout.addWidget(self.projects_list, 1)

        # Separator
        layout.addWidget(self._create_separator())

        # Saved Requests section
        requests_header = QHBoxLayout()
        requests_label = QLabel("Saved Requests")
        requests_label.setStyleSheet("font-weight: bold; padding: 8px;")
        requests_header.addWidget(requests_label)
        requests_header.addStretch()
        save_request_btn = QPushButton("Save")
        save_request_btn.setFixedSize(40, 28)
        save_request_btn.clicked.connect(self._on_save_request)
        requests_header.addWidget(save_request_btn)
        layout.addLayout(requests_header)

        self.requests_list = QListWidget()
        self.requests_list.currentItemChanged.connect(self._on_request_selected)
        layout.addWidget(self.requests_list, 1)

        # Separator
        layout.addWidget(self._create_separator())

        # History section
        history_header = QHBoxLayout()
        history_label = QLabel("History")
        history_label.setStyleSheet("font-weight: bold; padding: 8px;")
        history_header.addWidget(history_label)
        history_header.addStretch()
        clear_history_btn = QPushButton("Clear")
        clear_history_btn.setFixedSize(40, 28)
        clear_history_btn.clicked.connect(self._on_clear_history)
        history_header.addWidget(clear_history_btn)
        layout.addLayout(history_header)

        self.history_list = QListWidget()
        self.history_list.currentItemChanged.connect(self._on_history_selected)
        layout.addWidget(self.history_list, 1)

        return sidebar

    def _create_separator(self) -> QFrame:
        """Create a horizontal separator line."""
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        return line

    def _create_placeholder(self) -> QWidget:
        """Create placeholder shown when no project is selected."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignCenter)

        label = QLabel("Select a Project")
        label.setStyleSheet("font-size: 18px; color: gray;")
        layout.addWidget(label)

        sublabel = QLabel("Choose a project from the sidebar or create a new one")
        sublabel.setStyleSheet("color: gray;")
        layout.addWidget(sublabel)

        return widget

    def _refresh_projects(self):
        """Reload projects from database."""
        self.projects_list.clear()
        for project in get_all_projects(self.conn):
            item = QListWidgetItem(project.name)
            item.setData(Qt.UserRole, project)
            self.projects_list.addItem(item)

    # Placeholder methods - will be implemented in next tasks
    def _on_add_project(self): pass
    def _on_project_selected(self, current, previous): pass
    def _on_save_request(self): pass
    def _on_request_selected(self, current, previous): pass
    def _on_clear_history(self): pass
    def _on_history_selected(self, current, previous): pass
