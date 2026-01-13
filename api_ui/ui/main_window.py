"""Main window for API UI."""

import sqlite3
from typing import Optional

import qasync
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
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
from .theme import (
    icon, create_icon_button, create_section_title,
    create_title_label, create_subtitle_label, ADWAITA_DARK
)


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
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(260)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 16, 12, 12)
        layout.setSpacing(0)

        # Projects section
        projects_header = QHBoxLayout()
        projects_header.setContentsMargins(0, 0, 0, 8)
        projects_label = create_section_title("Projects")
        projects_header.addWidget(projects_label)
        projects_header.addStretch()
        add_project_btn = create_icon_button("list-add-symbolic", "New Project")
        add_project_btn.clicked.connect(self._on_add_project)
        projects_header.addWidget(add_project_btn)
        layout.addLayout(projects_header)

        self.projects_list = QListWidget()
        self.projects_list.currentItemChanged.connect(self._on_project_selected)
        layout.addWidget(self.projects_list, 1)

        # Saved Requests section
        requests_header = QHBoxLayout()
        requests_header.setContentsMargins(0, 20, 0, 8)
        requests_label = create_section_title("Saved Requests")
        requests_header.addWidget(requests_label)
        requests_header.addStretch()
        save_request_btn = create_icon_button("document-save-symbolic", "Save Request")
        save_request_btn.clicked.connect(self._on_save_request)
        requests_header.addWidget(save_request_btn)
        layout.addLayout(requests_header)

        self.requests_list = QListWidget()
        self.requests_list.currentItemChanged.connect(self._on_request_selected)
        layout.addWidget(self.requests_list, 1)

        # History section
        history_header = QHBoxLayout()
        history_header.setContentsMargins(0, 20, 0, 8)
        history_label = create_section_title("History")
        history_header.addWidget(history_label)
        history_header.addStretch()
        clear_history_btn = create_icon_button("edit-clear-all-symbolic", "Clear History")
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

        label = create_title_label("Select a Project")
        label.setStyleSheet(f"font-size: 18px; color: {ADWAITA_DARK.fg_secondary};")
        label.setAlignment(Qt.AlignCenter)
        layout.addWidget(label)

        sublabel = create_subtitle_label("Choose a project from the sidebar or create a new one")
        sublabel.setAlignment(Qt.AlignCenter)
        layout.addWidget(sublabel)

        return widget

    def _create_main_content(self) -> QWidget:
        """Create the main content area with Request and Auth tabs."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # Project header
        header = QHBoxLayout()
        header.setSpacing(12)

        self.project_name_label = create_title_label("")
        header.addWidget(self.project_name_label, 0, Qt.AlignmentFlag.AlignBaseline)

        self.base_url_label = create_subtitle_label("")
        header.addWidget(self.base_url_label, 0, Qt.AlignmentFlag.AlignBaseline)

        header.addStretch()

        settings_btn = create_icon_button("preferences-system-symbolic", "Project Settings")
        settings_btn.clicked.connect(self._on_project_settings)
        header.addWidget(settings_btn)

        layout.addLayout(header)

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
        layout.setContentsMargins(0, 16, 0, 0)
        layout.setSpacing(16)

        # Method + Path + Send row
        request_row = QHBoxLayout()
        request_row.setSpacing(8)

        self.method_combo = QComboBox()
        self.method_combo.addItems(["GET", "POST", "PUT", "PATCH", "DELETE"])
        self.method_combo.setFixedWidth(100)
        request_row.addWidget(self.method_combo)

        self.path_entry = QLineEdit()
        self.path_entry.setPlaceholderText("/api/endpoint")
        request_row.addWidget(self.path_entry)

        self.send_btn = QPushButton("Send")
        self.send_btn.setIcon(icon("document-send-symbolic"))
        self.send_btn.setProperty("accent", True)
        self.send_btn.setFixedWidth(100)
        self.send_btn.clicked.connect(self._on_send_request)
        request_row.addWidget(self.send_btn)

        layout.addLayout(request_row)

        # Request details tabs
        self.request_tabs = QTabWidget()
        self.request_tabs.setMaximumHeight(180)

        # Headers tab
        self.headers_edit = QPlainTextEdit()
        self.headers_edit.setPlaceholderText("Content-Type: application/json\nAuthorization: Bearer token")
        self.request_tabs.addTab(self.headers_edit, "Headers")

        # Query Params tab
        self.params_edit = QPlainTextEdit()
        self.params_edit.setPlaceholderText("page=1\nlimit=10")
        self.request_tabs.addTab(self.params_edit, "Params")

        # Body tab
        self.body_edit = QPlainTextEdit()
        self.body_edit.setPlaceholderText('{\n  "key": "value"\n}')
        self.body_highlighter = JsonHighlighter(self.body_edit.document())
        self.request_tabs.addTab(self.body_edit, "Body")

        layout.addWidget(self.request_tabs)

        # Response section header
        response_header = QHBoxLayout()
        response_header.setSpacing(12)

        response_label = create_section_title("Response")
        response_header.addWidget(response_label, 0, Qt.AlignmentFlag.AlignBaseline)

        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")
        response_header.addWidget(self.status_label, 0, Qt.AlignmentFlag.AlignBaseline)

        self.time_label = create_subtitle_label("")
        response_header.addWidget(self.time_label, 0, Qt.AlignmentFlag.AlignBaseline)

        self.size_label = create_subtitle_label("")
        response_header.addWidget(self.size_label, 0, Qt.AlignmentFlag.AlignBaseline)

        response_header.addStretch()

        copy_btn = create_icon_button("edit-copy-symbolic", "Copy Response")
        copy_btn.clicked.connect(self._on_copy_response)
        response_header.addWidget(copy_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        curl_btn = create_icon_button("utilities-terminal-symbolic", "Copy as cURL")
        curl_btn.clicked.connect(self._on_copy_curl)
        response_header.addWidget(curl_btn, 0, Qt.AlignmentFlag.AlignVCenter)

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
        layout.setContentsMargins(0, 16, 0, 0)
        layout.setSpacing(16)

        # Auth type selector
        auth_row = QHBoxLayout()
        auth_type_label = QLabel("Auth Type:")
        auth_row.addWidget(auth_type_label, 0, Qt.AlignmentFlag.AlignVCenter)

        self.auth_combo = QComboBox()
        self.auth_combo.addItems(["None", "API Key", "OAuth2 Client Credentials"])
        self.auth_combo.currentIndexChanged.connect(self._on_auth_type_changed)
        auth_row.addWidget(self.auth_combo, 0, Qt.AlignmentFlag.AlignVCenter)
        auth_row.addStretch()

        layout.addLayout(auth_row)

        # Stacked widget for different auth forms
        self.auth_stack = QStackedWidget()

        # None - empty widget
        self.auth_stack.addWidget(QWidget())

        # API Key form
        api_key_widget = QWidget()
        api_key_layout = QFormLayout(api_key_widget)
        api_key_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        api_key_layout.setSpacing(12)
        api_key_layout.setContentsMargins(0, 12, 0, 0)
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
        oauth2_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        oauth2_layout.setSpacing(12)
        oauth2_layout.setContentsMargins(0, 12, 0, 0)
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
        save_auth_btn.setProperty("accent", True)
        save_auth_btn.clicked.connect(self._on_save_auth)
        layout.addWidget(save_auth_btn)

        return widget

    def _on_auth_type_changed(self, index: int):
        """Handle auth type selection."""
        self.auth_stack.setCurrentIndex(index)

    @qasync.asyncSlot()
    async def _on_send_request(self):
        """Send the current request."""
        if not self.current_project:
            return

        self.send_btn.setEnabled(False)
        self.send_btn.setText("Sending...")

        try:
            entry = await self.http_client.send_request(
                project=self.current_project,
                method=self.method_combo.currentText(),
                path=self.path_entry.text(),
                headers=self._parse_headers(),
                query_params=self._parse_params(),
                body=self.body_edit.toPlainText() or None
            )

            self.session_history.append(entry)
            self._display_response(entry)
            self._update_history_list()

        finally:
            self.send_btn.setEnabled(True)
            self.send_btn.setText("Send")

    def _on_copy_response(self):
        """Copy response body to clipboard."""
        clipboard = QApplication.clipboard()
        clipboard.setText(self.response_formatted.toPlainText())

    def _on_copy_curl(self):
        """Copy request as cURL command."""
        if not self.session_history:
            return
        entry = self.session_history[-1]
        curl_cmd = HttpClient.format_curl(entry)
        clipboard = QApplication.clipboard()
        clipboard.setText(curl_cmd)

    @qasync.asyncSlot()
    async def _on_refresh_token(self):
        """Manually refresh OAuth2 token."""
        if not self.current_project:
            return

        try:
            token = await self.http_client.fetch_oauth2_token(self.current_project)
            if token:
                self.token_status_label.setText("Token acquired")
            else:
                self.token_status_label.setText("Failed to get token")
        except Exception as e:
            self.token_status_label.setText(f"Error: {e}")

    def _on_save_auth(self):
        """Save auth configuration to current project."""
        if not self.current_project:
            return

        index = self.auth_combo.currentIndex()
        if index == 0:
            self.current_project.auth_type = "none"
            self.current_project.auth_config = {}
        elif index == 1:
            self.current_project.auth_type = "api_key"
            self.current_project.auth_config = {
                "header": self.api_key_header.text(),
                "value": self.api_key_value.text()
            }
        else:
            self.current_project.auth_type = "oauth2_client_credentials"
            self.current_project.auth_config = {
                "token_url": self.oauth2_token_url.text(),
                "client_id": self.oauth2_client_id.text(),
                "client_secret": self.oauth2_client_secret.text(),
                "scope": self.oauth2_scope.text()
            }

        save_project(self.conn, self.current_project)

    def _refresh_projects(self):
        """Reload projects from database."""
        self.projects_list.clear()
        for project in get_all_projects(self.conn):
            item = QListWidgetItem(project.name)
            item.setData(Qt.UserRole, project)
            self.projects_list.addItem(item)

    def _on_add_project(self):
        """Show dialog to create new project."""
        dialog = QDialog(self)
        dialog.setWindowTitle("New Project")
        dialog.setMinimumWidth(350)
        layout = QVBoxLayout(dialog)
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)

        name_edit = QLineEdit()
        name_edit.setPlaceholderText("Project name")
        layout.addWidget(name_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec() == QDialog.Accepted:
            name = name_edit.text().strip()
            if name:
                project = Project(name=name)
                save_project(self.conn, project)
                self._refresh_projects()

    def _on_project_selected(self, current: QListWidgetItem, previous: QListWidgetItem):
        """Handle project selection."""
        if current is None:
            self.current_project = None
            return

        self.current_project = current.data(Qt.UserRole)

        # Replace placeholder with main content if needed
        if self.splitter.widget(1) == self.main_content and isinstance(self.main_content.layout().itemAt(0).widget(), QLabel):
            old_widget = self.main_content
            self.main_content = self._create_main_content()
            self.splitter.replaceWidget(1, self.main_content)
            old_widget.deleteLater()

        # Load project auth config into form
        self._load_project_auth()
        self._refresh_saved_requests()
        self._update_project_header()

    def _load_project_auth(self):
        """Load current project's auth config into the form."""
        if not self.current_project:
            return

        auth_type = self.current_project.auth_type
        config = self.current_project.auth_config

        if auth_type == "none":
            self.auth_combo.setCurrentIndex(0)
        elif auth_type == "api_key":
            self.auth_combo.setCurrentIndex(1)
            self.api_key_header.setText(config.get("header", ""))
            self.api_key_value.setText(config.get("value", ""))
        elif auth_type == "oauth2_client_credentials":
            self.auth_combo.setCurrentIndex(2)
            self.oauth2_token_url.setText(config.get("token_url", ""))
            self.oauth2_client_id.setText(config.get("client_id", ""))
            self.oauth2_client_secret.setText(config.get("client_secret", ""))
            self.oauth2_scope.setText(config.get("scope", ""))

    def _update_project_header(self):
        """Update project name and base URL in header."""
        if self.current_project:
            self.project_name_label.setText(self.current_project.name)
            self.base_url_label.setText(self.current_project.base_url or "No base URL")

    def _on_project_settings(self):
        """Show project settings dialog."""
        if not self.current_project:
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Project Settings")
        dialog.setMinimumWidth(400)
        layout = QFormLayout(dialog)
        layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        name_edit = QLineEdit(self.current_project.name)
        layout.addRow("Name:", name_edit)

        url_edit = QLineEdit(self.current_project.base_url)
        url_edit.setPlaceholderText("https://api.example.com")
        layout.addRow("Base URL:", url_edit)

        # Buttons
        btn_layout = QHBoxLayout()

        delete_btn = QPushButton("Delete Project")
        delete_btn.setProperty("destructive", True)
        btn_layout.addWidget(delete_btn)

        btn_layout.addStretch()

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        btn_layout.addWidget(buttons)

        layout.addRow(btn_layout)

        def on_delete():
            reply = QMessageBox.question(
                dialog, "Delete Project",
                f"Delete '{self.current_project.name}'? This cannot be undone.",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                delete_project(self.conn, self.current_project)
                self.current_project = None
                self._refresh_projects()
                old_widget = self.main_content
                self.main_content = self._create_placeholder()
                self.splitter.replaceWidget(1, self.main_content)
                old_widget.deleteLater()
                dialog.close()

        delete_btn.clicked.connect(on_delete)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        if dialog.exec() == QDialog.Accepted:
            self.current_project.name = name_edit.text()
            self.current_project.base_url = url_edit.text()
            save_project(self.conn, self.current_project)
            self._refresh_projects()
            self._update_project_header()

    def _refresh_saved_requests(self):
        """Reload saved requests for current project."""
        self.requests_list.clear()
        if not self.current_project or self.current_project.id is None:
            return

        for request in get_requests_by_project(self.conn, self.current_project.id):
            item = QListWidgetItem(f"{request.method} {request.name}")
            item.setData(Qt.UserRole, request)
            self.requests_list.addItem(item)

    def _on_save_request(self):
        """Save current request."""
        if not self.current_project or self.current_project.id is None:
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Save Request")
        dialog.setMinimumWidth(350)
        layout = QVBoxLayout(dialog)
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)

        name_edit = QLineEdit()
        name_edit.setPlaceholderText("Request name")
        layout.addWidget(name_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec() == QDialog.Accepted:
            name = name_edit.text().strip()
            if name:
                request = SavedRequest(
                    project_id=self.current_project.id,
                    name=name,
                    method=self.method_combo.currentText(),
                    path=self.path_entry.text(),
                    headers=self._parse_headers(),
                    query_params=self._parse_params(),
                    body=self.body_edit.toPlainText()
                )
                save_request(self.conn, request)
                self._refresh_saved_requests()

    def _on_request_selected(self, current: QListWidgetItem, previous: QListWidgetItem):
        """Load selected saved request into builder."""
        if current is None:
            return

        request = current.data(Qt.UserRole)
        self.method_combo.setCurrentText(request.method)
        self.path_entry.setText(request.path)

        # Set headers
        headers_text = "\n".join(f"{k}: {v}" for k, v in request.headers.items())
        self.headers_edit.setPlainText(headers_text)

        # Set params
        params_text = "\n".join(f"{k}={v}" for k, v in request.query_params.items())
        self.params_edit.setPlainText(params_text)

        # Set body
        self.body_edit.setPlainText(request.body)

    def _on_clear_history(self):
        """Clear session history."""
        self.session_history.clear()
        self._update_history_list()

    def _on_history_selected(self, current: QListWidgetItem, previous: QListWidgetItem):
        """Load history entry into response view."""
        if current is None:
            return
        entry = current.data(Qt.UserRole)
        self._display_response(entry)

    def _update_history_list(self):
        """Update history list in sidebar."""
        self.history_list.clear()
        for entry in reversed(self.session_history[-20:]):
            status = str(entry.status_code) if entry.status_code else "ERR"
            item = QListWidgetItem(f"{entry.method} {status}")
            item.setData(Qt.UserRole, entry)
            self.history_list.addItem(item)

    def _parse_headers(self) -> dict[str, str]:
        """Parse headers from text edit."""
        headers = {}
        for line in self.headers_edit.toPlainText().strip().split("\n"):
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip()] = value.strip()
        return headers

    def _parse_params(self) -> dict[str, str]:
        """Parse query params from text edit."""
        params = {}
        for line in self.params_edit.toPlainText().strip().split("\n"):
            if "=" in line:
                key, value = line.split("=", 1)
                params[key.strip()] = value.strip()
        return params

    def _display_response(self, entry: SessionHistoryEntry):
        """Display response in UI."""
        if entry.error:
            self.status_label.setText("Error")
            self.status_label.setStyleSheet(f"color: {ADWAITA_DARK.error};")
            self.response_formatted.setPlainText(entry.error)
            self.response_raw.setPlainText(entry.error)
        else:
            status = entry.status_code
            self.status_label.setText(str(status))

            if status and 200 <= status < 300:
                self.status_label.setStyleSheet(f"color: {ADWAITA_DARK.success};")
            elif status and 400 <= status < 500:
                self.status_label.setStyleSheet(f"color: {ADWAITA_DARK.warning};")
            else:
                self.status_label.setStyleSheet(f"color: {ADWAITA_DARK.error};")

            self.time_label.setText(f"{entry.elapsed_ms:.0f}ms")
            self.size_label.setText(f"{len(entry.response_body)} bytes")

            formatted = HttpClient.format_response(entry.response_body)
            self.response_formatted.setPlainText(formatted)
            self.response_raw.setPlainText(entry.response_body)

            headers_text = "\n".join(f"{k}: {v}" for k, v in entry.response_headers.items())
            self.response_headers_view.setPlainText(headers_text)
