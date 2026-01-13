# PySide6 Cross-Platform Rewrite Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Convert API UI from GTK4/libadwaita to PySide6 for cross-platform single-file executables.

**Architecture:** Extract business logic (models, database, HTTP client) into separate modules, then build new PySide6 UI that imports them. Use qasync to bridge Qt event loop with asyncio for non-blocking HTTP requests.

**Tech Stack:** PySide6, httpx, qasync, PyInstaller

---

## Task 1: Create Package Structure

**Files:**
- Create: `api_ui/__init__.py`
- Create: `api_ui/models.py`

**Step 1: Create package directory**

```bash
mkdir -p api_ui
```

**Step 2: Create `__init__.py`**

```python
"""API UI - A clean cross-platform API client."""

__version__ = "1.0.0"
```

**Step 3: Extract models to `api_ui/models.py`**

```python
"""Data models for API UI."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Optional


@dataclass
class Project:
    """Represents an API project."""
    id: Optional[int] = None
    name: str = ""
    base_url: str = ""
    auth_type: str = "none"  # none, api_key, oauth2_client_credentials
    auth_config: dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


@dataclass
class SavedRequest:
    """Represents a saved API request."""
    id: Optional[int] = None
    project_id: Optional[int] = None
    name: str = ""
    method: str = "GET"
    path: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    query_params: dict[str, str] = field(default_factory=dict)
    body: str = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


@dataclass
class SessionHistoryEntry:
    """In-memory only - represents a request/response pair."""
    method: str
    url: str
    request_headers: dict[str, str]
    request_body: str
    status_code: Optional[int] = None
    response_headers: dict[str, str] = field(default_factory=dict)
    response_body: str = ""
    elapsed_ms: float = 0.0
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class TokenCache:
    """In-memory only - cached OAuth2 token."""
    access_token: str
    expires_at: datetime

    def is_valid(self) -> bool:
        """Check if token is valid (not expired with 30s buffer)."""
        return datetime.now() < (self.expires_at - timedelta(seconds=30))
```

**Step 4: Commit**

```bash
git add api_ui/
git commit -m "refactor: extract data models to api_ui/models.py"
```

---

## Task 2: Extract Database Module

**Files:**
- Create: `api_ui/database.py`

**Step 1: Create `api_ui/database.py`**

```python
"""Database operations for API UI."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from .models import Project, SavedRequest

DB_PATH = Path.home() / ".local" / "share" / "api-ui" / "api-ui.db"


def init_db() -> sqlite3.Connection:
    """Initialize database and return connection."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            base_url TEXT NOT NULL DEFAULT '',
            auth_type TEXT NOT NULL DEFAULT 'none',
            auth_config TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS saved_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            method TEXT NOT NULL DEFAULT 'GET',
            path TEXT NOT NULL DEFAULT '',
            headers TEXT NOT NULL DEFAULT '{}',
            query_params TEXT NOT NULL DEFAULT '{}',
            body TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        )
    """)
    conn.commit()
    return conn


def save_project(conn: sqlite3.Connection, project: Project) -> Project:
    """Save project to database."""
    now = datetime.now().isoformat()
    if project.id is None:
        project.created_at = now
        project.updated_at = now
        cursor = conn.execute(
            """INSERT INTO projects (name, base_url, auth_type, auth_config, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (project.name, project.base_url, project.auth_type, json.dumps(project.auth_config),
             project.created_at, project.updated_at)
        )
        project.id = cursor.lastrowid
    else:
        project.updated_at = now
        conn.execute(
            """UPDATE projects SET name=?, base_url=?, auth_type=?, auth_config=?, updated_at=?
               WHERE id=?""",
            (project.name, project.base_url, project.auth_type, json.dumps(project.auth_config),
             project.updated_at, project.id)
        )
    conn.commit()
    return project


def delete_project(conn: sqlite3.Connection, project: Project) -> None:
    """Delete project from database."""
    if project.id is not None:
        conn.execute("DELETE FROM projects WHERE id=?", (project.id,))
        conn.commit()


def get_all_projects(conn: sqlite3.Connection) -> list[Project]:
    """Get all projects."""
    rows = conn.execute("SELECT * FROM projects ORDER BY name").fetchall()
    projects = []
    for row in rows:
        try:
            auth_config = json.loads(row["auth_config"])
        except json.JSONDecodeError:
            auth_config = {}
        projects.append(Project(
            id=row["id"], name=row["name"], base_url=row["base_url"],
            auth_type=row["auth_type"], auth_config=auth_config,
            created_at=row["created_at"], updated_at=row["updated_at"]
        ))
    return projects


def get_project_by_id(conn: sqlite3.Connection, project_id: int) -> Optional[Project]:
    """Get project by ID."""
    row = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
    if row is None:
        return None
    try:
        auth_config = json.loads(row["auth_config"])
    except json.JSONDecodeError:
        auth_config = {}
    return Project(
        id=row["id"], name=row["name"], base_url=row["base_url"],
        auth_type=row["auth_type"], auth_config=auth_config,
        created_at=row["created_at"], updated_at=row["updated_at"]
    )


def save_request(conn: sqlite3.Connection, request: SavedRequest) -> SavedRequest:
    """Save request to database."""
    now = datetime.now().isoformat()
    if request.id is None:
        request.created_at = now
        request.updated_at = now
        cursor = conn.execute(
            """INSERT INTO saved_requests
               (project_id, name, method, path, headers, query_params, body, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (request.project_id, request.name, request.method, request.path,
             json.dumps(request.headers), json.dumps(request.query_params), request.body,
             request.created_at, request.updated_at)
        )
        request.id = cursor.lastrowid
    else:
        request.updated_at = now
        conn.execute(
            """UPDATE saved_requests
               SET name=?, method=?, path=?, headers=?, query_params=?, body=?, updated_at=?
               WHERE id=?""",
            (request.name, request.method, request.path, json.dumps(request.headers),
             json.dumps(request.query_params), request.body, request.updated_at, request.id)
        )
    conn.commit()
    return request


def delete_request(conn: sqlite3.Connection, request: SavedRequest) -> None:
    """Delete request from database."""
    if request.id is not None:
        conn.execute("DELETE FROM saved_requests WHERE id=?", (request.id,))
        conn.commit()


def get_requests_by_project(conn: sqlite3.Connection, project_id: int) -> list[SavedRequest]:
    """Get all requests for a project."""
    rows = conn.execute(
        "SELECT * FROM saved_requests WHERE project_id=? ORDER BY name",
        (project_id,)
    ).fetchall()
    requests = []
    for row in rows:
        try:
            headers = json.loads(row["headers"])
        except json.JSONDecodeError:
            headers = {}
        try:
            query_params = json.loads(row["query_params"])
        except json.JSONDecodeError:
            query_params = {}
        requests.append(SavedRequest(
            id=row["id"], project_id=row["project_id"], name=row["name"],
            method=row["method"], path=row["path"],
            headers=headers, query_params=query_params,
            body=row["body"], created_at=row["created_at"], updated_at=row["updated_at"]
        ))
    return requests
```

**Step 2: Commit**

```bash
git add api_ui/database.py
git commit -m "refactor: extract database operations to api_ui/database.py"
```

---

## Task 3: Extract HTTP Client Module

**Files:**
- Create: `api_ui/http_client.py`

**Step 1: Create `api_ui/http_client.py`**

```python
"""HTTP client with OAuth2 support for API UI."""

import json
from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import urlencode

import httpx

from .models import Project, SessionHistoryEntry, TokenCache


class HttpClient:
    """HTTP client with OAuth2 token management."""

    def __init__(self):
        self.token_cache: dict[int, TokenCache] = {}

    async def fetch_oauth2_token(self, project: Project) -> Optional[str]:
        """Fetch OAuth2 token using client credentials."""
        config = project.auth_config
        token_url = config.get("token_url", "")
        client_id = config.get("client_id", "")
        client_secret = config.get("client_secret", "")
        scope = config.get("scope", "")

        if not token_url or not client_id or not client_secret:
            return None

        data = {"grant_type": "client_credentials"}
        if scope:
            data["scope"] = scope

        async with httpx.AsyncClient() as client:
            response = await client.post(
                token_url,
                data=data,
                auth=(client_id, client_secret),
                timeout=30.0
            )
            response.raise_for_status()
            token_data = response.json()

            access_token = token_data.get("access_token")
            expires_in = token_data.get("expires_in", 3600)

            if access_token and project.id is not None:
                expires_at = datetime.now() + timedelta(seconds=expires_in)
                self.token_cache[project.id] = TokenCache(access_token, expires_at)
                return access_token

        return None

    def get_cached_token(self, project_id: int) -> Optional[str]:
        """Get cached token if valid."""
        if project_id in self.token_cache:
            token = self.token_cache[project_id]
            if token.is_valid():
                return token.access_token
        return None

    def build_headers(self, project: Project, extra_headers: dict[str, str]) -> dict[str, str]:
        """Build request headers including auth."""
        headers = extra_headers.copy()

        auth_type = project.auth_type
        config = project.auth_config

        if auth_type == "api_key":
            header_name = config.get("header", "")
            header_value = config.get("value", "")
            if header_name and header_value:
                headers[header_name] = header_value

        elif auth_type == "oauth2_client_credentials":
            if project.id is not None:
                token = self.get_cached_token(project.id)
                if token:
                    headers["Authorization"] = f"Bearer {token}"

        return headers

    async def send_request(
        self,
        project: Project,
        method: str,
        path: str,
        headers: dict[str, str],
        query_params: dict[str, str],
        body: Optional[str]
    ) -> SessionHistoryEntry:
        """Send HTTP request and return history entry."""
        base_url = project.base_url.rstrip("/")
        url = base_url + path
        if query_params:
            url += "?" + urlencode(query_params)

        # Ensure token is fresh for OAuth2
        if project.auth_type == "oauth2_client_credentials":
            if project.id is None or not self.get_cached_token(project.id):
                await self.fetch_oauth2_token(project)

        request_headers = self.build_headers(project, headers)

        if body and method in ["POST", "PUT", "PATCH"] and "Content-Type" not in request_headers:
            request_headers["Content-Type"] = "application/json"

        history_entry = SessionHistoryEntry(
            method=method,
            url=url,
            request_headers=request_headers.copy(),
            request_body=body or ""
        )

        try:
            async with httpx.AsyncClient() as client:
                start = datetime.now()
                response = await client.request(
                    method=method,
                    url=url,
                    headers=request_headers,
                    content=body,
                    timeout=30.0
                )
                elapsed = (datetime.now() - start).total_seconds() * 1000

                history_entry.status_code = response.status_code
                history_entry.response_headers = dict(response.headers)
                history_entry.response_body = response.text
                history_entry.elapsed_ms = elapsed

        except Exception as e:
            history_entry.error = str(e)

        return history_entry

    @staticmethod
    def format_curl(entry: SessionHistoryEntry) -> str:
        """Format request as cURL command."""
        parts = ["curl"]

        if entry.method != "GET":
            parts.append(f"-X {entry.method}")

        for key, value in entry.request_headers.items():
            parts.append(f"-H '{key}: {value}'")

        if entry.request_body:
            escaped_body = entry.request_body.replace("'", "'\\''")
            parts.append(f"-d '{escaped_body}'")

        parts.append(f"'{entry.url}'")

        return " \\\n  ".join(parts)

    @staticmethod
    def format_response(body: str) -> str:
        """Try to format response as pretty JSON."""
        try:
            parsed = json.loads(body)
            return json.dumps(parsed, indent=2)
        except json.JSONDecodeError:
            return body
```

**Step 2: Commit**

```bash
git add api_ui/http_client.py
git commit -m "refactor: extract HTTP client to api_ui/http_client.py"
```

---

## Task 4: Update Dependencies

**Files:**
- Modify: `requirements.txt`
- Create: `pyproject.toml`

**Step 1: Update `requirements.txt`**

```
PySide6>=6.6.0
httpx[http2]>=0.27.0
qasync>=0.27.0
```

**Step 2: Create `pyproject.toml`**

```toml
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "api-ui"
version = "1.0.0"
description = "A clean cross-platform API client"
readme = "README.md"
requires-python = ">=3.10"
dependencies = [
    "PySide6>=6.6.0",
    "httpx[http2]>=0.27.0",
    "qasync>=0.27.0",
]

[project.optional-dependencies]
dev = [
    "pyinstaller>=6.0.0",
]

[project.scripts]
api-ui = "api_ui.main:main"

[project.gui-scripts]
api-ui-gui = "api_ui.main:main"
```

**Step 3: Commit**

```bash
git add requirements.txt pyproject.toml
git commit -m "build: update dependencies for PySide6"
```

---

## Task 5: Create JSON Syntax Highlighter

**Files:**
- Create: `api_ui/ui/__init__.py`
- Create: `api_ui/ui/syntax.py`

**Step 1: Create UI package**

```bash
mkdir -p api_ui/ui
```

**Step 2: Create `api_ui/ui/__init__.py`**

```python
"""UI components for API UI."""
```

**Step 3: Create `api_ui/ui/syntax.py`**

```python
"""JSON syntax highlighting for PySide6."""

import re
from PySide6.QtCore import Qt
from PySide6.QtGui import QSyntaxHighlighter, QTextCharFormat, QColor, QFont


class JsonHighlighter(QSyntaxHighlighter):
    """Syntax highlighter for JSON."""

    def __init__(self, parent=None):
        super().__init__(parent)

        # Define formats
        self.formats = {}

        # String format (green)
        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#2ec27e"))
        self.formats["string"] = string_format

        # Number format (blue)
        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#1c71d8"))
        self.formats["number"] = number_format

        # Keywords (orange) - true, false, null
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#e5a50a"))
        self.formats["keyword"] = keyword_format

        # Property names (purple)
        property_format = QTextCharFormat()
        property_format.setForeground(QColor("#9141ac"))
        self.formats["property"] = property_format

        # Define patterns
        self.patterns = [
            # Property names (before colon)
            (re.compile(r'"([^"\\]|\\.)*"\s*(?=:)'), "property"),
            # String values
            (re.compile(r'"([^"\\]|\\.)*"'), "string"),
            # Numbers
            (re.compile(r'\b-?\d+\.?\d*([eE][+-]?\d+)?\b'), "number"),
            # Keywords
            (re.compile(r'\b(true|false|null)\b'), "keyword"),
        ]

    def highlightBlock(self, text: str):
        """Apply highlighting to a block of text."""
        for pattern, format_name in self.patterns:
            for match in pattern.finditer(text):
                start = match.start()
                length = match.end() - start
                self.setFormat(start, length, self.formats[format_name])
```

**Step 4: Commit**

```bash
git add api_ui/ui/
git commit -m "feat: add JSON syntax highlighter for PySide6"
```

---

## Task 6: Create Main Window - Part 1 (Structure)

**Files:**
- Create: `api_ui/ui/main_window.py`

**Step 1: Create `api_ui/ui/main_window.py` with window structure**

```python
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
```

**Step 2: Commit**

```bash
git add api_ui/ui/main_window.py
git commit -m "feat: add main window structure with sidebar"
```

---

## Task 7: Create Main Window - Part 2 (Request Panel)

**Files:**
- Modify: `api_ui/ui/main_window.py`

**Step 1: Add request panel creation method after `_create_placeholder`**

Add this method to MainWindow class:

```python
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

    # Placeholder methods
    def _on_project_settings(self): pass
    def _on_send_request(self): pass
    def _on_copy_response(self): pass
    def _on_copy_curl(self): pass
```

**Step 2: Commit**

```bash
git add api_ui/ui/main_window.py
git commit -m "feat: add request panel to main window"
```

---

## Task 8: Create Main Window - Part 3 (Auth Panel)

**Files:**
- Modify: `api_ui/ui/main_window.py`

**Step 1: Add auth tab creation method**

Add this method to MainWindow class:

```python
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
    def _on_refresh_token(self): pass
    def _on_save_auth(self): pass
```

**Step 2: Commit**

```bash
git add api_ui/ui/main_window.py
git commit -m "feat: add auth panel to main window"
```

---

## Task 9: Implement Event Handlers - Part 1 (Projects)

**Files:**
- Modify: `api_ui/ui/main_window.py`

**Step 1: Implement project-related event handlers**

Replace placeholder methods with implementations:

```python
    def _on_add_project(self):
        """Show dialog to create new project."""
        dialog = QDialog(self)
        dialog.setWindowTitle("New Project")
        layout = QVBoxLayout(dialog)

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
            self.splitter.replaceWidget(1, self._create_main_content())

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

        name_edit = QLineEdit(self.current_project.name)
        layout.addRow("Name:", name_edit)

        url_edit = QLineEdit(self.current_project.base_url)
        url_edit.setPlaceholderText("https://api.example.com")
        layout.addRow("Base URL:", url_edit)

        # Buttons
        btn_layout = QHBoxLayout()

        delete_btn = QPushButton("Delete Project")
        delete_btn.setStyleSheet("color: #c01c28;")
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
                self.splitter.replaceWidget(1, self._create_placeholder())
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
```

**Step 2: Commit**

```bash
git add api_ui/ui/main_window.py
git commit -m "feat: implement project event handlers"
```

---

## Task 10: Implement Event Handlers - Part 2 (Requests & History)

**Files:**
- Modify: `api_ui/ui/main_window.py`

**Step 1: Implement request and history handlers**

```python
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
        layout = QVBoxLayout(dialog)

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
```

**Step 2: Commit**

```bash
git add api_ui/ui/main_window.py
git commit -m "feat: implement request and history handlers"
```

---

## Task 11: Implement Event Handlers - Part 3 (HTTP & Auth)

**Files:**
- Modify: `api_ui/ui/main_window.py`

**Step 1: Add imports at top of file**

```python
import qasync
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QClipboard
```

**Step 2: Implement HTTP and auth handlers**

```python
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

    def _display_response(self, entry: SessionHistoryEntry):
        """Display response in UI."""
        if entry.error:
            self.status_label.setText("Error")
            self.status_label.setStyleSheet("color: #c01c28;")
            self.response_formatted.setPlainText(entry.error)
            self.response_raw.setPlainText(entry.error)
        else:
            status = entry.status_code
            self.status_label.setText(str(status))

            if status and 200 <= status < 300:
                self.status_label.setStyleSheet("color: #2ec27e;")
            elif status and 400 <= status < 500:
                self.status_label.setStyleSheet("color: #e5a50a;")
            else:
                self.status_label.setStyleSheet("color: #c01c28;")

            self.time_label.setText(f"{entry.elapsed_ms:.0f}ms")
            self.size_label.setText(f"{len(entry.response_body)} bytes")

            formatted = HttpClient.format_response(entry.response_body)
            self.response_formatted.setPlainText(formatted)
            self.response_raw.setPlainText(entry.response_body)

            headers_text = "\n".join(f"{k}: {v}" for k, v in entry.response_headers.items())
            self.response_headers_view.setPlainText(headers_text)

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
                self.token_status_label.setText(f"Token: {token[:20]}...")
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
```

**Step 3: Commit**

```bash
git add api_ui/ui/main_window.py
git commit -m "feat: implement HTTP and auth handlers with qasync"
```

---

## Task 12: Create Main Entry Point

**Files:**
- Create: `api_ui/main.py`

**Step 1: Create `api_ui/main.py`**

```python
"""Entry point for API UI."""

import sys
import asyncio

import qasync
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont

from .database import init_db
from .ui.main_window import MainWindow


def main():
    """Main entry point."""
    app = QApplication(sys.argv)
    app.setApplicationName("API UI")
    app.setStyle("Fusion")

    # Set up async event loop
    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)

    # Initialize database
    conn = init_db()

    # Create and show main window
    window = MainWindow(conn)
    window.show()

    # Run event loop
    with loop:
        loop.run_forever()

    # Cleanup
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

**Step 2: Commit**

```bash
git add api_ui/main.py
git commit -m "feat: add main entry point with qasync event loop"
```

---

## Task 13: Create PyInstaller Spec

**Files:**
- Create: `api_ui.spec`

**Step 1: Create `api_ui.spec`**

```python
# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['api_ui/main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        'PySide6.QtSvg',
        'PySide6.QtSvgWidgets',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='API-UI',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
```

**Step 2: Commit**

```bash
git add api_ui.spec
git commit -m "build: add PyInstaller spec for single-file executable"
```

---

## Task 14: Create GitHub Actions Workflow

**Files:**
- Create: `.github/workflows/build.yml`

**Step 1: Create workflow file**

```bash
mkdir -p .github/workflows
```

```yaml
name: Build

on:
  push:
    tags:
      - 'v*'
  workflow_dispatch:

jobs:
  build:
    strategy:
      matrix:
        include:
          - os: ubuntu-latest
            artifact: API-UI-Linux
          - os: windows-latest
            artifact: API-UI-Windows.exe
          - os: macos-latest
            artifact: API-UI-macOS

    runs-on: ${{ matrix.os }}

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -e ".[dev]"

      - name: Build executable
        run: pyinstaller api_ui.spec

      - name: Upload artifact
        uses: actions/upload-artifact@v4
        with:
          name: ${{ matrix.artifact }}
          path: dist/API-UI*
```

**Step 2: Commit**

```bash
git add .github/
git commit -m "ci: add GitHub Actions workflow for cross-platform builds"
```

---

## Task 15: Test and Polish

**Step 1: Install dependencies in worktree**

```bash
cd /path/to/worktree
pip install -e ".[dev]"
```

**Step 2: Run the application**

```bash
python -m api_ui.main
```

**Step 3: Test all features**

- Create a project
- Set base URL
- Configure auth (API Key and OAuth2)
- Send requests
- View responses
- Save requests
- View history

**Step 4: Build executable**

```bash
pyinstaller api_ui.spec
./dist/API-UI  # or API-UI.exe on Windows
```

**Step 5: Final commit**

```bash
git add -A
git commit -m "chore: final polish and testing"
```

---

## Task 16: Remove Old GTK Code

**Files:**
- Delete: `api_ui.py` (old single file)
- Delete: `api-ui.desktop` (GTK-specific)

**Step 1: Remove old files**

```bash
rm api_ui.py api-ui.desktop
```

**Step 2: Commit**

```bash
git add -A
git commit -m "chore: remove old GTK implementation"
```

---

## Summary

After completing all tasks, you'll have:

1. **Modular codebase**: `api_ui/` package with models, database, http_client, and ui modules
2. **Cross-platform UI**: PySide6-based window that works on Linux, Windows, macOS
3. **Async HTTP**: qasync integration for non-blocking requests
4. **Single-file executables**: PyInstaller builds for all platforms
5. **CI/CD**: GitHub Actions for automated builds on release
