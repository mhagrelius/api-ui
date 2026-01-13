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

    def _create_main_content(self) -> QWidget:
        """Create the main content area with Request and Auth tabs."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)

        # Project header
        header = QHBoxLayout()
        self.project_name_label = QLabel()
        self.project_name_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        header.addWidget(self.project_name_label)

        self.base_url_label = QLabel()
        self.base_url_label.setStyleSheet("color: gray;")
        header.addWidget(self.base_url_label)

        header.addStretch()

        settings_btn = QPushButton("Settings")
        settings_btn.clicked.connect(self._on_project_settings)
        header.addWidget(settings_btn)

        layout.addLayout(header)
        layout.addWidget(self._create_separator())

        # Main tabs
        self.main_tabs = QTabWidget()
        layout.addWidget(self.main_tabs)

        # Request tab
        request_tab = self._create_request_tab()
        self.main_tabs.addTab(request_tab, "Request")

        # Auth tab
        auth_tab = self._create_auth_tab()
        self.main_tabs.addTab(auth_tab, "Auth")

        return widget

    def _create_request_tab(self) -> QWidget:
        """Create the request builder tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Method + Path + Send row
        request_row = QHBoxLayout()

        self.method_combo = QComboBox()
        self.method_combo.addItems(["GET", "POST", "PUT", "PATCH", "DELETE"])
        self.method_combo.setFixedWidth(100)
        request_row.addWidget(self.method_combo)

        self.path_entry = QLineEdit()
        self.path_entry.setPlaceholderText("/path/to/endpoint")
        request_row.addWidget(self.path_entry)

        self.send_btn = QPushButton("Send")
        self.send_btn.setStyleSheet("background-color: #1c71d8; color: white; padding: 6px 16px;")
        self.send_btn.clicked.connect(self._on_send_request)
        request_row.addWidget(self.send_btn)

        layout.addLayout(request_row)

        # Request details tabs
        self.request_tabs = QTabWidget()
        self.request_tabs.setMaximumHeight(200)

        # Headers tab
        self.headers_edit = QPlainTextEdit()
        self.headers_edit.setPlaceholderText("Header-Name: value\nAnother-Header: value")
        self.request_tabs.addTab(self.headers_edit, "Headers")

        # Query Params tab
        self.params_edit = QPlainTextEdit()
        self.params_edit.setPlaceholderText("param=value\nanother=value")
        self.request_tabs.addTab(self.params_edit, "Query Params")

        # Body tab
        self.body_edit = QPlainTextEdit()
        self.body_edit.setPlaceholderText('{"key": "value"}')
        self.body_highlighter = JsonHighlighter(self.body_edit.document())
        self.request_tabs.addTab(self.body_edit, "Body")

        layout.addWidget(self.request_tabs)

        # Response section
        response_header = QHBoxLayout()
        response_label = QLabel("Response")
        response_label.setStyleSheet("font-weight: bold;")
        response_header.addWidget(response_label)

        self.status_label = QLabel()
        response_header.addWidget(self.status_label)

        self.time_label = QLabel()
        self.time_label.setStyleSheet("color: gray;")
        response_header.addWidget(self.time_label)

        self.size_label = QLabel()
        self.size_label.setStyleSheet("color: gray;")
        response_header.addWidget(self.size_label)

        response_header.addStretch()

        copy_btn = QPushButton("Copy")
        copy_btn.clicked.connect(self._on_copy_response)
        response_header.addWidget(copy_btn)

        curl_btn = QPushButton("cURL")
        curl_btn.clicked.connect(self._on_copy_curl)
        response_header.addWidget(curl_btn)

        layout.addLayout(response_header)

        # Response tabs
        self.response_tabs = QTabWidget()

        self.response_formatted = QPlainTextEdit()
        self.response_formatted.setReadOnly(True)
        self.response_highlighter = JsonHighlighter(self.response_formatted.document())
        self.response_tabs.addTab(self.response_formatted, "Formatted")

        self.response_raw = QPlainTextEdit()
        self.response_raw.setReadOnly(True)
        self.response_tabs.addTab(self.response_raw, "Raw")

        self.response_headers_view = QPlainTextEdit()
        self.response_headers_view.setReadOnly(True)
        self.response_tabs.addTab(self.response_headers_view, "Headers")

        layout.addWidget(self.response_tabs)

        return widget

    def _create_auth_tab(self) -> QWidget:
        """Create the auth configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Auth type selector
        auth_row = QHBoxLayout()
        auth_row.addWidget(QLabel("Auth Type:"))

        self.auth_combo = QComboBox()
        self.auth_combo.addItems(["None", "API Key", "OAuth2 Client Credentials"])
        self.auth_combo.currentIndexChanged.connect(self._on_auth_type_changed)
        auth_row.addWidget(self.auth_combo)
        auth_row.addStretch()

        layout.addLayout(auth_row)

        # Stacked widget for different auth forms
        self.auth_stack = QStackedWidget()

        # None - empty widget
        self.auth_stack.addWidget(QWidget())

        # API Key form
        api_key_widget = QWidget()
        api_key_layout = QFormLayout(api_key_widget)
        self.api_key_header = QLineEdit()
        self.api_key_header.setPlaceholderText("X-API-Key")
        api_key_layout.addRow("Header Name:", self.api_key_header)
        self.api_key_value = QLineEdit()
        self.api_key_value.setEchoMode(QLineEdit.Password)
        api_key_layout.addRow("Header Value:", self.api_key_value)
        self.auth_stack.addWidget(api_key_widget)

        # OAuth2 form
        oauth2_widget = QWidget()
        oauth2_layout = QFormLayout(oauth2_widget)
        self.oauth2_token_url = QLineEdit()
        self.oauth2_token_url.setPlaceholderText("https://auth.example.com/oauth/token")
        oauth2_layout.addRow("Token URL:", self.oauth2_token_url)
        self.oauth2_client_id = QLineEdit()
        oauth2_layout.addRow("Client ID:", self.oauth2_client_id)
        self.oauth2_client_secret = QLineEdit()
        self.oauth2_client_secret.setEchoMode(QLineEdit.Password)
        oauth2_layout.addRow("Client Secret:", self.oauth2_client_secret)
        self.oauth2_scope = QLineEdit()
        self.oauth2_scope.setPlaceholderText("read write (optional)")
        oauth2_layout.addRow("Scope:", self.oauth2_scope)

        self.token_status_label = QLabel("No token")
        oauth2_layout.addRow("Status:", self.token_status_label)

        refresh_btn = QPushButton("Refresh Token")
        refresh_btn.clicked.connect(self._on_refresh_token)
        oauth2_layout.addRow("", refresh_btn)

        self.auth_stack.addWidget(oauth2_widget)

        layout.addWidget(self.auth_stack)

        # Save button
        layout.addStretch()
        save_auth_btn = QPushButton("Save Auth Configuration")
        save_auth_btn.clicked.connect(self._on_save_auth)
        layout.addWidget(save_auth_btn)

        return widget

    def _on_auth_type_changed(self, index: int):
        """Handle auth type selection."""
        self.auth_stack.setCurrentIndex(index)

    # Placeholder methods
    def _on_project_settings(self): pass
    def _on_send_request(self): pass
    def _on_copy_response(self): pass
    def _on_copy_curl(self): pass
    def _on_refresh_token(self): pass
    def _on_save_auth(self): pass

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
