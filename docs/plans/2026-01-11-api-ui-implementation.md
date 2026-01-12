# API UI Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a GTK 4 API client for testing HTTP APIs with OAuth2 support, project-based organization, and clean request/response inspection.

**Architecture:** Single-file Python application using GTK 4 + Libadwaita for UI, httpx for async HTTP, SQLite for persistence. Two-panel layout with sidebar (projects, requests, history) and main area (tabbed request builder + response viewer).

**Tech Stack:** Python 3.14, GTK 4.20, Libadwaita 1.x, GtkSourceView 5, httpx, sqlite3

---

## Task 1: Project Setup

**Files:**
- Create: `requirements.txt`
- Create: `.gitignore`

**Step 1: Create requirements.txt**

```
httpx[http2]>=0.27.0
```

**Step 2: Create .gitignore**

```
.venv/
__pycache__/
*.pyc
*.pyo
.eggs/
*.egg-info/
dist/
build/
.pytest_cache/
```

**Step 3: Install dependencies**

Run: `source .venv/bin/activate && pip install -r requirements.txt`
Expected: Successfully installed httpx and dependencies

**Step 4: Verify GTK 4 and Libadwaita available**

Run: `source .venv/bin/activate && python3 -c "import gi; gi.require_version('Gtk', '4.0'); gi.require_version('Adw', '1'); gi.require_version('GtkSource', '5'); from gi.repository import Gtk, Adw, GtkSource; print('GTK', Gtk.MAJOR_VERSION, 'Adw', Adw.MAJOR_VERSION, 'GtkSource OK')"`
Expected: `GTK 4 Adw 1 GtkSource OK`

**Step 5: Commit**

```bash
git add requirements.txt .gitignore
git commit -m "chore: add project dependencies and gitignore"
```

---

## Task 2: Database Layer

**Files:**
- Create: `api_ui.py`

**Step 1: Create database module with schema**

```python
#!/usr/bin/env python3
"""API UI - A clean API client for Linux."""

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

# Database location
DB_PATH = Path.home() / ".local" / "share" / "api-ui" / "api-ui.db"


def init_db() -> sqlite3.Connection:
    """Initialize database and return connection."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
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


@dataclass
class Project:
    """Represents an API project."""
    id: Optional[int] = None
    name: str = ""
    base_url: str = ""
    auth_type: str = "none"  # none, api_key, oauth2_client_credentials
    auth_config: dict = field(default_factory=dict)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def save(self, conn: sqlite3.Connection) -> "Project":
        """Save project to database."""
        now = datetime.now().isoformat()
        if self.id is None:
            self.created_at = now
            self.updated_at = now
            cursor = conn.execute(
                """INSERT INTO projects (name, base_url, auth_type, auth_config, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (self.name, self.base_url, self.auth_type, json.dumps(self.auth_config),
                 self.created_at, self.updated_at)
            )
            self.id = cursor.lastrowid
        else:
            self.updated_at = now
            conn.execute(
                """UPDATE projects SET name=?, base_url=?, auth_type=?, auth_config=?, updated_at=?
                   WHERE id=?""",
                (self.name, self.base_url, self.auth_type, json.dumps(self.auth_config),
                 self.updated_at, self.id)
            )
        conn.commit()
        return self

    def delete(self, conn: sqlite3.Connection) -> None:
        """Delete project from database."""
        if self.id is not None:
            conn.execute("DELETE FROM projects WHERE id=?", (self.id,))
            conn.commit()

    @staticmethod
    def get_all(conn: sqlite3.Connection) -> list["Project"]:
        """Get all projects."""
        rows = conn.execute("SELECT * FROM projects ORDER BY name").fetchall()
        return [Project(
            id=row["id"], name=row["name"], base_url=row["base_url"],
            auth_type=row["auth_type"], auth_config=json.loads(row["auth_config"]),
            created_at=row["created_at"], updated_at=row["updated_at"]
        ) for row in rows]

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, project_id: int) -> Optional["Project"]:
        """Get project by ID."""
        row = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        if row is None:
            return None
        return Project(
            id=row["id"], name=row["name"], base_url=row["base_url"],
            auth_type=row["auth_type"], auth_config=json.loads(row["auth_config"]),
            created_at=row["created_at"], updated_at=row["updated_at"]
        )


@dataclass
class SavedRequest:
    """Represents a saved API request."""
    id: Optional[int] = None
    project_id: Optional[int] = None
    name: str = ""
    method: str = "GET"
    path: str = ""
    headers: dict = field(default_factory=dict)
    query_params: dict = field(default_factory=dict)
    body: str = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def save(self, conn: sqlite3.Connection) -> "SavedRequest":
        """Save request to database."""
        now = datetime.now().isoformat()
        if self.id is None:
            self.created_at = now
            self.updated_at = now
            cursor = conn.execute(
                """INSERT INTO saved_requests
                   (project_id, name, method, path, headers, query_params, body, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (self.project_id, self.name, self.method, self.path,
                 json.dumps(self.headers), json.dumps(self.query_params), self.body,
                 self.created_at, self.updated_at)
            )
            self.id = cursor.lastrowid
        else:
            self.updated_at = now
            conn.execute(
                """UPDATE saved_requests
                   SET name=?, method=?, path=?, headers=?, query_params=?, body=?, updated_at=?
                   WHERE id=?""",
                (self.name, self.method, self.path, json.dumps(self.headers),
                 json.dumps(self.query_params), self.body, self.updated_at, self.id)
            )
        conn.commit()
        return self

    def delete(self, conn: sqlite3.Connection) -> None:
        """Delete request from database."""
        if self.id is not None:
            conn.execute("DELETE FROM saved_requests WHERE id=?", (self.id,))
            conn.commit()

    @staticmethod
    def get_by_project(conn: sqlite3.Connection, project_id: int) -> list["SavedRequest"]:
        """Get all requests for a project."""
        rows = conn.execute(
            "SELECT * FROM saved_requests WHERE project_id=? ORDER BY name",
            (project_id,)
        ).fetchall()
        return [SavedRequest(
            id=row["id"], project_id=row["project_id"], name=row["name"],
            method=row["method"], path=row["path"],
            headers=json.loads(row["headers"]), query_params=json.loads(row["query_params"]),
            body=row["body"], created_at=row["created_at"], updated_at=row["updated_at"]
        ) for row in rows]


@dataclass
class SessionHistoryEntry:
    """In-memory only - represents a request/response pair."""
    method: str
    url: str
    request_headers: dict
    request_body: str
    status_code: Optional[int] = None
    response_headers: dict = field(default_factory=dict)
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
        from datetime import timedelta
        return datetime.now() < (self.expires_at - timedelta(seconds=30))


if __name__ == "__main__":
    # Quick test
    conn = init_db()
    print(f"Database initialized at {DB_PATH}")
    projects = Project.get_all(conn)
    print(f"Found {len(projects)} projects")
    conn.close()
```

**Step 2: Run to verify database initialization**

Run: `source .venv/bin/activate && python api_ui.py`
Expected: `Database initialized at /home/matty/.local/share/api-ui/api-ui.db` and `Found 0 projects`

**Step 3: Commit**

```bash
git add api_ui.py
git commit -m "feat: add database layer with Project and SavedRequest models"
```

---

## Task 3: Application Window Shell

**Files:**
- Modify: `api_ui.py`

**Step 1: Add GTK imports and Application class after the dataclasses**

Add after the `TokenCache` class and before `if __name__`:

```python
# GTK imports
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, Gio, GLib, GtkSource


class ApiUiWindow(Adw.ApplicationWindow):
    """Main application window."""

    def __init__(self, app: Adw.Application, conn: sqlite3.Connection):
        super().__init__(application=app, title="API UI")
        self.conn = conn
        self.set_default_size(1200, 800)

        # Main layout: HeaderBar + content
        self.main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_content(self.main_box)

        # Header bar
        self.header = Adw.HeaderBar()
        self.main_box.append(self.header)

        # Placeholder content
        placeholder = Adw.StatusPage(
            title="API UI",
            description="A clean API client for Linux",
            icon_name="network-transmit-receive-symbolic"
        )
        self.main_box.append(placeholder)


class ApiUiApp(Adw.Application):
    """Main application."""

    def __init__(self):
        super().__init__(
            application_id="com.github.api-ui",
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS
        )
        self.conn: Optional[sqlite3.Connection] = None

    def do_activate(self):
        """Called when app is activated."""
        self.conn = init_db()
        win = ApiUiWindow(self, self.conn)
        win.present()

    def do_shutdown(self):
        """Called when app is shutting down."""
        if self.conn:
            self.conn.close()
        Adw.Application.do_shutdown(self)


def main():
    app = ApiUiApp()
    return app.run(None)
```

**Step 2: Update the `if __name__` block**

Replace the existing `if __name__` block:

```python
if __name__ == "__main__":
    main()
```

**Step 3: Run to verify window appears**

Run: `source .venv/bin/activate && python api_ui.py`
Expected: GTK window appears with "API UI" title and placeholder content

**Step 4: Commit**

```bash
git add api_ui.py
git commit -m "feat: add GTK application shell with main window"
```

---

## Task 4: Sidebar with Projects List

**Files:**
- Modify: `api_ui.py`

**Step 1: Replace ApiUiWindow class with sidebar implementation**

Replace the entire `ApiUiWindow` class:

```python
class ApiUiWindow(Adw.ApplicationWindow):
    """Main application window."""

    def __init__(self, app: Adw.Application, conn: sqlite3.Connection):
        super().__init__(application=app, title="API UI")
        self.conn = conn
        self.current_project: Optional[Project] = None
        self.session_history: list[SessionHistoryEntry] = []
        self.token_cache: dict[int, TokenCache] = {}  # project_id -> TokenCache

        self.set_default_size(1200, 800)

        # Main layout
        self.main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_content(self.main_box)

        # Header bar
        self.header = Adw.HeaderBar()
        self.header.set_title_widget(Gtk.Label(label="API UI"))
        self.main_box.append(self.header)

        # Paned container for sidebar + main
        self.paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.paned.set_vexpand(True)
        self.paned.set_position(280)
        self.main_box.append(self.paned)

        # Sidebar
        self.sidebar = self._create_sidebar()
        self.paned.set_start_child(self.sidebar)

        # Main content placeholder
        self.main_content = Adw.StatusPage(
            title="Select a Project",
            description="Choose a project from the sidebar or create a new one",
            icon_name="folder-symbolic"
        )
        self.main_content.set_hexpand(True)
        self.paned.set_end_child(self.main_content)

        # Load projects
        self._refresh_projects()

    def _create_sidebar(self) -> Gtk.Box:
        """Create the sidebar with projects, requests, and history."""
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        sidebar.set_size_request(250, -1)
        sidebar.add_css_class("sidebar")

        # Projects section
        projects_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        projects_header.set_margin_start(12)
        projects_header.set_margin_end(6)
        projects_header.set_margin_top(12)
        projects_header.set_margin_bottom(6)

        projects_label = Gtk.Label(label="Projects")
        projects_label.add_css_class("heading")
        projects_label.set_xalign(0)
        projects_label.set_hexpand(True)
        projects_header.append(projects_label)

        add_project_btn = Gtk.Button(icon_name="list-add-symbolic")
        add_project_btn.add_css_class("flat")
        add_project_btn.set_tooltip_text("New Project")
        add_project_btn.connect("clicked", self._on_add_project)
        projects_header.append(add_project_btn)

        sidebar.append(projects_header)

        # Projects list
        self.projects_list = Gtk.ListBox()
        self.projects_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.projects_list.add_css_class("navigation-sidebar")
        self.projects_list.connect("row-selected", self._on_project_selected)

        projects_scroll = Gtk.ScrolledWindow()
        projects_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        projects_scroll.set_vexpand(True)
        projects_scroll.set_child(self.projects_list)
        sidebar.append(projects_scroll)

        return sidebar

    def _refresh_projects(self):
        """Reload projects from database."""
        # Clear existing
        while row := self.projects_list.get_row_at_index(0):
            self.projects_list.remove(row)

        # Add projects
        for project in Project.get_all(self.conn):
            row = Gtk.ListBoxRow()
            row.project = project  # Store reference

            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            box.set_margin_start(12)
            box.set_margin_end(12)
            box.set_margin_top(8)
            box.set_margin_bottom(8)

            label = Gtk.Label(label=project.name)
            label.set_xalign(0)
            label.set_hexpand(True)
            label.set_ellipsize(3)  # PANGO_ELLIPSIZE_END
            box.append(label)

            row.set_child(box)
            self.projects_list.append(row)

    def _on_add_project(self, button):
        """Show dialog to create new project."""
        dialog = Adw.MessageDialog(
            transient_for=self,
            heading="New Project",
            body="Enter a name for the new project:"
        )

        # Add entry
        entry = Gtk.Entry()
        entry.set_placeholder_text("Project name")
        entry.set_margin_start(24)
        entry.set_margin_end(24)
        dialog.set_extra_child(entry)

        dialog.add_response("cancel", "Cancel")
        dialog.add_response("create", "Create")
        dialog.set_response_appearance("create", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("create")

        def on_response(dialog, response):
            if response == "create":
                name = entry.get_text().strip()
                if name:
                    project = Project(name=name)
                    project.save(self.conn)
                    self._refresh_projects()

        dialog.connect("response", on_response)
        dialog.present()

    def _on_project_selected(self, listbox, row):
        """Handle project selection."""
        if row is None:
            self.current_project = None
            return

        self.current_project = row.project
        # For now, just update status page
        self.main_content.set_title(self.current_project.name)
        self.main_content.set_description(self.current_project.base_url or "No base URL set")
```

**Step 2: Run to verify sidebar works**

Run: `source .venv/bin/activate && python api_ui.py`
Expected: Window with sidebar showing "Projects" header and + button. Clicking + opens dialog. Creating project adds it to list.

**Step 3: Commit**

```bash
git add api_ui.py
git commit -m "feat: add sidebar with projects list and create dialog"
```

---

## Task 5: Main Content Area with Tabs

**Files:**
- Modify: `api_ui.py`

**Step 1: Add method to create main content area**

Add this method to `ApiUiWindow` class after `_on_project_selected`:

```python
    def _create_main_content(self) -> Gtk.Box:
        """Create the main content area with Request and Auth tabs."""
        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main.set_hexpand(True)

        # Tab bar
        self.main_tabs = Gtk.Notebook()
        self.main_tabs.set_vexpand(True)
        main.append(self.main_tabs)

        # Request tab
        request_page = self._create_request_tab()
        self.main_tabs.append_page(request_page, Gtk.Label(label="Request"))

        # Auth tab
        auth_page = self._create_auth_tab()
        self.main_tabs.append_page(auth_page, Gtk.Label(label="Auth"))

        return main

    def _create_request_tab(self) -> Gtk.Box:
        """Create the request builder tab."""
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        page.set_margin_start(12)
        page.set_margin_end(12)
        page.set_margin_top(12)
        page.set_margin_bottom(12)

        # Method + Path + Send row
        request_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        # Method dropdown
        self.method_dropdown = Gtk.DropDown.new_from_strings(["GET", "POST", "PUT", "PATCH", "DELETE"])
        self.method_dropdown.set_size_request(100, -1)
        request_row.append(self.method_dropdown)

        # Path entry
        self.path_entry = Gtk.Entry()
        self.path_entry.set_placeholder_text("/path/to/endpoint")
        self.path_entry.set_hexpand(True)
        request_row.append(self.path_entry)

        # Send button
        self.send_btn = Gtk.Button(label="Send")
        self.send_btn.add_css_class("suggested-action")
        self.send_btn.connect("clicked", self._on_send_request)
        request_row.append(self.send_btn)

        page.append(request_row)

        # Sub-tabs for Headers, Query Params, Body
        self.request_notebook = Gtk.Notebook()
        self.request_notebook.set_vexpand(False)
        self.request_notebook.set_size_request(-1, 200)

        # Headers tab
        self.headers_box = self._create_key_value_editor("headers")
        self.request_notebook.append_page(self.headers_box, Gtk.Label(label="Headers"))

        # Query Params tab
        self.params_box = self._create_key_value_editor("params")
        self.request_notebook.append_page(self.params_box, Gtk.Label(label="Query Params"))

        # Body tab
        self.body_view = self._create_source_view()
        body_scroll = Gtk.ScrolledWindow()
        body_scroll.set_child(self.body_view)
        self.request_notebook.append_page(body_scroll, Gtk.Label(label="Body"))

        page.append(self.request_notebook)

        # Response section
        response_label = Gtk.Label(label="Response")
        response_label.set_xalign(0)
        response_label.add_css_class("heading")
        page.append(response_label)

        # Response status bar
        self.response_status = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.status_label = Gtk.Label(label="")
        self.time_label = Gtk.Label(label="")
        self.size_label = Gtk.Label(label="")
        self.response_status.append(self.status_label)
        self.response_status.append(self.time_label)
        self.response_status.append(self.size_label)
        page.append(self.response_status)

        # Response notebook (Formatted, Raw, Headers)
        self.response_notebook = Gtk.Notebook()
        self.response_notebook.set_vexpand(True)

        # Formatted response
        self.response_formatted = self._create_source_view()
        self.response_formatted.set_editable(False)
        formatted_scroll = Gtk.ScrolledWindow()
        formatted_scroll.set_child(self.response_formatted)
        self.response_notebook.append_page(formatted_scroll, Gtk.Label(label="Formatted"))

        # Raw response
        self.response_raw = Gtk.TextView()
        self.response_raw.set_editable(False)
        self.response_raw.set_monospace(True)
        raw_scroll = Gtk.ScrolledWindow()
        raw_scroll.set_child(self.response_raw)
        self.response_notebook.append_page(raw_scroll, Gtk.Label(label="Raw"))

        # Response headers
        self.response_headers = Gtk.TextView()
        self.response_headers.set_editable(False)
        self.response_headers.set_monospace(True)
        headers_scroll = Gtk.ScrolledWindow()
        headers_scroll.set_child(self.response_headers)
        self.response_notebook.append_page(headers_scroll, Gtk.Label(label="Headers"))

        page.append(self.response_notebook)

        return page

    def _create_auth_tab(self) -> Gtk.Box:
        """Create the auth configuration tab."""
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        page.set_margin_start(12)
        page.set_margin_end(12)
        page.set_margin_top(12)
        page.set_margin_bottom(12)

        # Auth type selector
        auth_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        auth_label = Gtk.Label(label="Auth Type:")
        auth_row.append(auth_label)

        self.auth_dropdown = Gtk.DropDown.new_from_strings(["None", "API Key", "OAuth2 Client Credentials"])
        self.auth_dropdown.connect("notify::selected", self._on_auth_type_changed)
        auth_row.append(self.auth_dropdown)
        page.append(auth_row)

        # Auth config stack (different forms for each type)
        self.auth_stack = Gtk.Stack()
        self.auth_stack.set_vexpand(True)

        # None - empty
        self.auth_stack.add_named(Gtk.Box(), "none")

        # API Key form
        api_key_form = self._create_api_key_form()
        self.auth_stack.add_named(api_key_form, "api_key")

        # OAuth2 form
        oauth2_form = self._create_oauth2_form()
        self.auth_stack.add_named(oauth2_form, "oauth2")

        page.append(self.auth_stack)

        # Save auth button
        save_auth_btn = Gtk.Button(label="Save Auth Configuration")
        save_auth_btn.connect("clicked", self._on_save_auth)
        page.append(save_auth_btn)

        return page

    def _create_api_key_form(self) -> Gtk.Box:
        """Create API key configuration form."""
        form = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)

        # Header name
        header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header_row.append(Gtk.Label(label="Header Name:"))
        self.api_key_header = Gtk.Entry()
        self.api_key_header.set_placeholder_text("X-API-Key")
        self.api_key_header.set_hexpand(True)
        header_row.append(self.api_key_header)
        form.append(header_row)

        # Header value
        value_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        value_row.append(Gtk.Label(label="Header Value:"))
        self.api_key_value = Gtk.PasswordEntry()
        self.api_key_value.set_show_peek_icon(True)
        self.api_key_value.set_hexpand(True)
        value_row.append(self.api_key_value)
        form.append(value_row)

        return form

    def _create_oauth2_form(self) -> Gtk.Box:
        """Create OAuth2 client credentials form."""
        form = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)

        # Token URL
        url_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        url_row.append(Gtk.Label(label="Token URL:"))
        self.oauth2_token_url = Gtk.Entry()
        self.oauth2_token_url.set_placeholder_text("https://auth.example.com/oauth/token")
        self.oauth2_token_url.set_hexpand(True)
        url_row.append(self.oauth2_token_url)
        form.append(url_row)

        # Client ID
        id_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        id_row.append(Gtk.Label(label="Client ID:"))
        self.oauth2_client_id = Gtk.Entry()
        self.oauth2_client_id.set_hexpand(True)
        id_row.append(self.oauth2_client_id)
        form.append(id_row)

        # Client Secret
        secret_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        secret_row.append(Gtk.Label(label="Client Secret:"))
        self.oauth2_client_secret = Gtk.PasswordEntry()
        self.oauth2_client_secret.set_show_peek_icon(True)
        self.oauth2_client_secret.set_hexpand(True)
        secret_row.append(self.oauth2_client_secret)
        form.append(secret_row)

        # Scope
        scope_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        scope_row.append(Gtk.Label(label="Scope:"))
        self.oauth2_scope = Gtk.Entry()
        self.oauth2_scope.set_placeholder_text("read write (optional)")
        self.oauth2_scope.set_hexpand(True)
        scope_row.append(self.oauth2_scope)
        form.append(scope_row)

        # Token status
        self.token_status_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.token_status_box.set_margin_top(12)
        self.token_status_label = Gtk.Label(label="No token")
        self.token_status_label.set_xalign(0)
        self.token_status_box.append(self.token_status_label)

        token_actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        refresh_token_btn = Gtk.Button(label="Refresh Token")
        refresh_token_btn.connect("clicked", self._on_refresh_token)
        token_actions.append(refresh_token_btn)
        self.token_status_box.append(token_actions)

        form.append(self.token_status_box)

        return form

    def _create_key_value_editor(self, name: str) -> Gtk.Box:
        """Create a key-value pair editor."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)

        # Store rows
        setattr(self, f"{name}_rows", [])

        # Scrolled list
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)

        list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        list_box.set_margin_start(8)
        list_box.set_margin_end(8)
        list_box.set_margin_top(8)
        setattr(self, f"{name}_list", list_box)
        scroll.set_child(list_box)
        box.append(scroll)

        # Add button
        add_btn = Gtk.Button(label=f"+ Add {name.replace('_', ' ').title()}")
        add_btn.connect("clicked", lambda b: self._add_key_value_row(name))
        box.append(add_btn)

        # Add initial empty row
        self._add_key_value_row(name)

        return box

    def _add_key_value_row(self, name: str):
        """Add a key-value row to the editor."""
        list_box = getattr(self, f"{name}_list")
        rows = getattr(self, f"{name}_rows")

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

        key_entry = Gtk.Entry()
        key_entry.set_placeholder_text("Key")
        key_entry.set_hexpand(True)
        row.append(key_entry)

        value_entry = Gtk.Entry()
        value_entry.set_placeholder_text("Value")
        value_entry.set_hexpand(True)
        row.append(value_entry)

        remove_btn = Gtk.Button(icon_name="list-remove-symbolic")
        remove_btn.add_css_class("flat")
        remove_btn.connect("clicked", lambda b: self._remove_key_value_row(name, row))
        row.append(remove_btn)

        rows.append((row, key_entry, value_entry))
        list_box.append(row)

    def _remove_key_value_row(self, name: str, row: Gtk.Box):
        """Remove a key-value row."""
        list_box = getattr(self, f"{name}_list")
        rows = getattr(self, f"{name}_rows")

        for i, (r, k, v) in enumerate(rows):
            if r == row:
                rows.pop(i)
                break
        list_box.remove(row)

    def _create_source_view(self) -> GtkSource.View:
        """Create a GtkSourceView for JSON editing."""
        buffer = GtkSource.Buffer()
        lang_manager = GtkSource.LanguageManager.get_default()
        buffer.set_language(lang_manager.get_language("json"))

        # Use style scheme that respects dark/light mode
        style_manager = GtkSource.StyleSchemeManager.get_default()
        scheme = style_manager.get_scheme("Adwaita")
        if scheme:
            buffer.set_style_scheme(scheme)

        view = GtkSource.View(buffer=buffer)
        view.set_show_line_numbers(True)
        view.set_monospace(True)
        view.set_tab_width(2)
        view.set_insert_spaces_instead_of_tabs(True)
        view.set_auto_indent(True)

        return view

    def _on_auth_type_changed(self, dropdown, param):
        """Handle auth type selection."""
        selected = dropdown.get_selected()
        if selected == 0:
            self.auth_stack.set_visible_child_name("none")
        elif selected == 1:
            self.auth_stack.set_visible_child_name("api_key")
        else:
            self.auth_stack.set_visible_child_name("oauth2")

    def _on_save_auth(self, button):
        """Save auth configuration to current project."""
        if not self.current_project:
            return

        selected = self.auth_dropdown.get_selected()
        if selected == 0:
            self.current_project.auth_type = "none"
            self.current_project.auth_config = {}
        elif selected == 1:
            self.current_project.auth_type = "api_key"
            self.current_project.auth_config = {
                "header": self.api_key_header.get_text(),
                "value": self.api_key_value.get_text()
            }
        else:
            self.current_project.auth_type = "oauth2_client_credentials"
            self.current_project.auth_config = {
                "token_url": self.oauth2_token_url.get_text(),
                "client_id": self.oauth2_client_id.get_text(),
                "client_secret": self.oauth2_client_secret.get_text(),
                "scope": self.oauth2_scope.get_text()
            }

        self.current_project.save(self.conn)

    def _on_refresh_token(self, button):
        """Manually refresh OAuth2 token."""
        # Will implement in HTTP task
        pass

    def _on_send_request(self, button):
        """Send the current request."""
        # Will implement in HTTP task
        pass
```

**Step 2: Update `_on_project_selected` to switch to main content**

Replace the `_on_project_selected` method:

```python
    def _on_project_selected(self, listbox, row):
        """Handle project selection."""
        if row is None:
            self.current_project = None
            return

        self.current_project = row.project

        # Replace placeholder with main content if needed
        if isinstance(self.paned.get_end_child(), Adw.StatusPage):
            self.paned.set_end_child(self._create_main_content())

        # Load project auth config into form
        self._load_project_auth()

    def _load_project_auth(self):
        """Load current project's auth config into the form."""
        if not self.current_project:
            return

        auth_type = self.current_project.auth_type
        config = self.current_project.auth_config

        if auth_type == "none":
            self.auth_dropdown.set_selected(0)
        elif auth_type == "api_key":
            self.auth_dropdown.set_selected(1)
            self.api_key_header.set_text(config.get("header", ""))
            self.api_key_value.set_text(config.get("value", ""))
        elif auth_type == "oauth2_client_credentials":
            self.auth_dropdown.set_selected(2)
            self.oauth2_token_url.set_text(config.get("token_url", ""))
            self.oauth2_client_id.set_text(config.get("client_id", ""))
            self.oauth2_client_secret.set_text(config.get("client_secret", ""))
            self.oauth2_scope.set_text(config.get("scope", ""))
```

**Step 3: Run to verify tabs and forms work**

Run: `source .venv/bin/activate && python api_ui.py`
Expected: Create a project, select it, see Request/Auth tabs. Request tab has method dropdown, path entry, sub-tabs for headers/params/body. Auth tab has auth type dropdown with different forms.

**Step 4: Commit**

```bash
git add api_ui.py
git commit -m "feat: add request builder and auth configuration tabs"
```

---

## Task 6: HTTP Client and Request Execution

**Files:**
- Modify: `api_ui.py`

**Step 1: Add httpx import at top of file**

Add after other imports at top:

```python
import asyncio
from urllib.parse import urlencode
import httpx
```

**Step 2: Add async HTTP methods to ApiUiWindow**

Add these methods to the `ApiUiWindow` class:

```python
    def _get_key_value_dict(self, name: str) -> dict:
        """Get dictionary from key-value editor."""
        rows = getattr(self, f"{name}_rows", [])
        result = {}
        for row, key_entry, value_entry in rows:
            key = key_entry.get_text().strip()
            value = value_entry.get_text().strip()
            if key:
                result[key] = value
        return result

    def _build_request_headers(self) -> dict:
        """Build headers including auth."""
        headers = self._get_key_value_dict("headers")

        if self.current_project:
            auth_type = self.current_project.auth_type
            config = self.current_project.auth_config

            if auth_type == "api_key":
                header_name = config.get("header", "")
                header_value = config.get("value", "")
                if header_name and header_value:
                    headers[header_name] = header_value

            elif auth_type == "oauth2_client_credentials":
                # Check token cache
                project_id = self.current_project.id
                if project_id in self.token_cache:
                    token = self.token_cache[project_id]
                    if token.is_valid():
                        headers["Authorization"] = f"Bearer {token.access_token}"

        return headers

    async def _fetch_oauth2_token(self) -> Optional[str]:
        """Fetch OAuth2 token using client credentials."""
        if not self.current_project:
            return None

        config = self.current_project.auth_config
        token_url = config.get("token_url", "")
        client_id = config.get("client_id", "")
        client_secret = config.get("client_secret", "")
        scope = config.get("scope", "")

        if not token_url or not client_id or not client_secret:
            return None

        data = {"grant_type": "client_credentials"}
        if scope:
            data["scope"] = scope

        try:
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

                if access_token:
                    from datetime import timedelta
                    expires_at = datetime.now() + timedelta(seconds=expires_in)
                    self.token_cache[self.current_project.id] = TokenCache(access_token, expires_at)

                    # Update UI
                    GLib.idle_add(self._update_token_status, access_token, expires_at)
                    return access_token

        except Exception as e:
            GLib.idle_add(self._show_token_error, str(e))
            return None

        return None

    def _update_token_status(self, token: str, expires_at: datetime):
        """Update token status in UI."""
        display_token = token[:20] + "..." if len(token) > 20 else token
        time_left = expires_at - datetime.now()
        minutes = int(time_left.total_seconds() / 60)
        self.token_status_label.set_text(f"Token: {display_token}\nExpires in {minutes} minutes")

    def _show_token_error(self, error: str):
        """Show token error in UI."""
        self.token_status_label.set_text(f"Error: {error}")

    async def _send_request_async(self):
        """Send HTTP request asynchronously."""
        if not self.current_project:
            return

        method_idx = self.method_dropdown.get_selected()
        methods = ["GET", "POST", "PUT", "PATCH", "DELETE"]
        method = methods[method_idx]

        path = self.path_entry.get_text().strip()
        base_url = self.current_project.base_url.rstrip("/")
        query_params = self._get_key_value_dict("params")

        url = base_url + path
        if query_params:
            url += "?" + urlencode(query_params)

        # Ensure token is fresh for OAuth2
        if self.current_project.auth_type == "oauth2_client_credentials":
            project_id = self.current_project.id
            if project_id not in self.token_cache or not self.token_cache[project_id].is_valid():
                await self._fetch_oauth2_token()

        headers = self._build_request_headers()

        body = None
        if method in ["POST", "PUT", "PATCH"]:
            body = self.body_view.get_buffer().get_text(
                self.body_view.get_buffer().get_start_iter(),
                self.body_view.get_buffer().get_end_iter(),
                False
            )
            if body and "Content-Type" not in headers:
                headers["Content-Type"] = "application/json"

        # Create history entry
        history_entry = SessionHistoryEntry(
            method=method,
            url=url,
            request_headers=headers.copy(),
            request_body=body or ""
        )

        try:
            async with httpx.AsyncClient() as client:
                start = datetime.now()
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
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

        self.session_history.append(history_entry)

        # Update UI on main thread
        GLib.idle_add(self._display_response, history_entry)

    def _display_response(self, entry: SessionHistoryEntry):
        """Display response in UI."""
        if entry.error:
            self.status_label.set_text(f"Error")
            self.status_label.remove_css_class("success")
            self.status_label.add_css_class("error")
            self.response_formatted.get_buffer().set_text(entry.error)
            self.response_raw.get_buffer().set_text(entry.error)
        else:
            status = entry.status_code
            self.status_label.set_text(f"{status}")

            self.status_label.remove_css_class("success")
            self.status_label.remove_css_class("warning")
            self.status_label.remove_css_class("error")

            if 200 <= status < 300:
                self.status_label.add_css_class("success")
            elif 400 <= status < 500:
                self.status_label.add_css_class("warning")
            else:
                self.status_label.add_css_class("error")

            self.time_label.set_text(f"{entry.elapsed_ms:.0f}ms")
            self.size_label.set_text(f"{len(entry.response_body)} bytes")

            # Format JSON if possible
            try:
                parsed = json.loads(entry.response_body)
                formatted = json.dumps(parsed, indent=2)
                self.response_formatted.get_buffer().set_text(formatted)
            except json.JSONDecodeError:
                self.response_formatted.get_buffer().set_text(entry.response_body)

            self.response_raw.get_buffer().set_text(entry.response_body)

            # Response headers
            headers_text = "\n".join(f"{k}: {v}" for k, v in entry.response_headers.items())
            self.response_headers.get_buffer().set_text(headers_text)

        # Re-enable send button
        self.send_btn.set_sensitive(True)
        self.send_btn.set_label("Send")

    def _on_send_request(self, button):
        """Send the current request."""
        if not self.current_project:
            return

        button.set_sensitive(False)
        button.set_label("Sending...")

        # Run async in background
        def run_async():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self._send_request_async())
            loop.close()

        import threading
        thread = threading.Thread(target=run_async)
        thread.start()

    def _on_refresh_token(self, button):
        """Manually refresh OAuth2 token."""
        if not self.current_project:
            return

        def run_async():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self._fetch_oauth2_token())
            loop.close()

        import threading
        thread = threading.Thread(target=run_async)
        thread.start()
```

**Step 3: Run to verify HTTP requests work**

Run: `source .venv/bin/activate && python api_ui.py`
Expected: Create project with base URL like `https://httpbin.org`, send GET request to `/get`, see response with status, time, and formatted JSON.

**Step 4: Commit**

```bash
git add api_ui.py
git commit -m "feat: add HTTP client with OAuth2 token management"
```

---

## Task 7: Saved Requests and Session History

**Files:**
- Modify: `api_ui.py`

**Step 1: Add saved requests and history sections to sidebar**

Update `_create_sidebar` method - add after the projects scroll section:

```python
        # Separator
        sidebar.append(Gtk.Separator())

        # Saved Requests section
        requests_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        requests_header.set_margin_start(12)
        requests_header.set_margin_end(6)
        requests_header.set_margin_top(12)
        requests_header.set_margin_bottom(6)

        requests_label = Gtk.Label(label="Saved Requests")
        requests_label.add_css_class("heading")
        requests_label.set_xalign(0)
        requests_label.set_hexpand(True)
        requests_header.append(requests_label)

        save_request_btn = Gtk.Button(icon_name="document-save-symbolic")
        save_request_btn.add_css_class("flat")
        save_request_btn.set_tooltip_text("Save Current Request")
        save_request_btn.connect("clicked", self._on_save_request)
        requests_header.append(save_request_btn)

        sidebar.append(requests_header)

        # Saved requests list
        self.requests_list = Gtk.ListBox()
        self.requests_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.requests_list.add_css_class("navigation-sidebar")
        self.requests_list.connect("row-selected", self._on_request_selected)

        requests_scroll = Gtk.ScrolledWindow()
        requests_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        requests_scroll.set_vexpand(True)
        requests_scroll.set_child(self.requests_list)
        sidebar.append(requests_scroll)

        # Separator
        sidebar.append(Gtk.Separator())

        # Session History section
        history_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        history_header.set_margin_start(12)
        history_header.set_margin_end(6)
        history_header.set_margin_top(12)
        history_header.set_margin_bottom(6)

        history_label = Gtk.Label(label="History")
        history_label.add_css_class("heading")
        history_label.set_xalign(0)
        history_label.set_hexpand(True)
        history_header.append(history_label)

        clear_history_btn = Gtk.Button(icon_name="user-trash-symbolic")
        clear_history_btn.add_css_class("flat")
        clear_history_btn.set_tooltip_text("Clear History")
        clear_history_btn.connect("clicked", self._on_clear_history)
        history_header.append(clear_history_btn)

        sidebar.append(history_header)

        # History list
        self.history_list = Gtk.ListBox()
        self.history_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.history_list.add_css_class("navigation-sidebar")
        self.history_list.connect("row-selected", self._on_history_selected)

        history_scroll = Gtk.ScrolledWindow()
        history_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        history_scroll.set_vexpand(True)
        history_scroll.set_child(self.history_list)
        sidebar.append(history_scroll)
```

**Step 2: Add methods for saved requests and history**

Add these methods to `ApiUiWindow`:

```python
    def _refresh_saved_requests(self):
        """Reload saved requests for current project."""
        while row := self.requests_list.get_row_at_index(0):
            self.requests_list.remove(row)

        if not self.current_project:
            return

        for request in SavedRequest.get_by_project(self.conn, self.current_project.id):
            row = Gtk.ListBoxRow()
            row.saved_request = request

            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            box.set_margin_start(12)
            box.set_margin_end(12)
            box.set_margin_top(6)
            box.set_margin_bottom(6)

            method_label = Gtk.Label(label=request.method)
            method_label.add_css_class("dim-label")
            method_label.set_size_request(50, -1)
            box.append(method_label)

            name_label = Gtk.Label(label=request.name)
            name_label.set_xalign(0)
            name_label.set_hexpand(True)
            name_label.set_ellipsize(3)
            box.append(name_label)

            row.set_child(box)
            self.requests_list.append(row)

    def _on_save_request(self, button):
        """Save current request."""
        if not self.current_project:
            return

        dialog = Adw.MessageDialog(
            transient_for=self,
            heading="Save Request",
            body="Enter a name for this request:"
        )

        entry = Gtk.Entry()
        entry.set_placeholder_text("Request name")
        entry.set_margin_start(24)
        entry.set_margin_end(24)
        dialog.set_extra_child(entry)

        dialog.add_response("cancel", "Cancel")
        dialog.add_response("save", "Save")
        dialog.set_response_appearance("save", Adw.ResponseAppearance.SUGGESTED)

        def on_response(dialog, response):
            if response == "save":
                name = entry.get_text().strip()
                if name:
                    method_idx = self.method_dropdown.get_selected()
                    methods = ["GET", "POST", "PUT", "PATCH", "DELETE"]

                    body = self.body_view.get_buffer().get_text(
                        self.body_view.get_buffer().get_start_iter(),
                        self.body_view.get_buffer().get_end_iter(),
                        False
                    )

                    request = SavedRequest(
                        project_id=self.current_project.id,
                        name=name,
                        method=methods[method_idx],
                        path=self.path_entry.get_text(),
                        headers=self._get_key_value_dict("headers"),
                        query_params=self._get_key_value_dict("params"),
                        body=body
                    )
                    request.save(self.conn)
                    self._refresh_saved_requests()

        dialog.connect("response", on_response)
        dialog.present()

    def _on_request_selected(self, listbox, row):
        """Load selected saved request into builder."""
        if row is None:
            return

        request = row.saved_request
        methods = ["GET", "POST", "PUT", "PATCH", "DELETE"]
        self.method_dropdown.set_selected(methods.index(request.method))
        self.path_entry.set_text(request.path)

        # Clear and populate headers
        self._clear_key_value_editor("headers")
        for key, value in request.headers.items():
            self._add_key_value_row("headers")
            rows = self.headers_rows
            rows[-1][1].set_text(key)
            rows[-1][2].set_text(value)

        # Clear and populate params
        self._clear_key_value_editor("params")
        for key, value in request.query_params.items():
            self._add_key_value_row("params")
            rows = self.params_rows
            rows[-1][1].set_text(key)
            rows[-1][2].set_text(value)

        # Set body
        self.body_view.get_buffer().set_text(request.body)

    def _clear_key_value_editor(self, name: str):
        """Clear all rows from key-value editor."""
        list_box = getattr(self, f"{name}_list")
        rows = getattr(self, f"{name}_rows")

        for row, key_entry, value_entry in rows:
            list_box.remove(row)
        rows.clear()

    def _update_history_list(self):
        """Update history list in sidebar."""
        while row := self.history_list.get_row_at_index(0):
            self.history_list.remove(row)

        for entry in reversed(self.session_history[-20:]):  # Show last 20
            row = Gtk.ListBoxRow()
            row.history_entry = entry

            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            box.set_margin_start(12)
            box.set_margin_end(12)
            box.set_margin_top(6)
            box.set_margin_bottom(6)

            method_label = Gtk.Label(label=entry.method)
            method_label.add_css_class("dim-label")
            method_label.set_size_request(40, -1)
            box.append(method_label)

            # Show just path part
            from urllib.parse import urlparse
            path = urlparse(entry.url).path or "/"
            path_label = Gtk.Label(label=path)
            path_label.set_xalign(0)
            path_label.set_hexpand(True)
            path_label.set_ellipsize(3)
            box.append(path_label)

            if entry.status_code:
                status = Gtk.Label(label=str(entry.status_code))
                if 200 <= entry.status_code < 300:
                    status.add_css_class("success")
                elif 400 <= entry.status_code < 500:
                    status.add_css_class("warning")
                else:
                    status.add_css_class("error")
                box.append(status)

            row.set_child(box)
            self.history_list.append(row)

    def _on_history_selected(self, listbox, row):
        """Load history entry into response view."""
        if row is None:
            return
        self._display_response(row.history_entry)

    def _on_clear_history(self, button):
        """Clear session history."""
        self.session_history.clear()
        self._update_history_list()
```

**Step 3: Update `_display_response` to also update history list**

Add at the end of `_display_response` method:

```python
        self._update_history_list()
```

**Step 4: Update `_on_project_selected` to refresh saved requests**

Add at the end of `_on_project_selected`:

```python
        self._refresh_saved_requests()
```

**Step 5: Run to verify saved requests and history work**

Run: `source .venv/bin/activate && python api_ui.py`
Expected: Send requests, see them appear in history. Save request, see it in saved requests list. Click saved request to load it.

**Step 6: Commit**

```bash
git add api_ui.py
git commit -m "feat: add saved requests and session history"
```

---

## Task 8: Project Settings (Base URL, Edit, Delete)

**Files:**
- Modify: `api_ui.py`

**Step 1: Add project settings to header bar**

Update `_create_main_content` to add settings button in a local header:

Add at the start of the method, after creating `main`:

```python
        # Project header with settings
        project_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        project_header.set_margin_start(12)
        project_header.set_margin_end(12)
        project_header.set_margin_top(8)
        project_header.set_margin_bottom(8)

        self.project_name_label = Gtk.Label()
        self.project_name_label.add_css_class("title-2")
        self.project_name_label.set_xalign(0)
        self.project_name_label.set_hexpand(True)
        project_header.append(self.project_name_label)

        self.base_url_label = Gtk.Label()
        self.base_url_label.add_css_class("dim-label")
        project_header.append(self.base_url_label)

        settings_btn = Gtk.Button(icon_name="emblem-system-symbolic")
        settings_btn.add_css_class("flat")
        settings_btn.set_tooltip_text("Project Settings")
        settings_btn.connect("clicked", self._on_project_settings)
        project_header.append(settings_btn)

        main.append(project_header)
        main.append(Gtk.Separator())
```

**Step 2: Add project settings methods**

Add these methods to `ApiUiWindow`:

```python
    def _update_project_header(self):
        """Update project name and base URL in header."""
        if self.current_project:
            self.project_name_label.set_text(self.current_project.name)
            self.base_url_label.set_text(self.current_project.base_url or "No base URL")

    def _on_project_settings(self, button):
        """Show project settings dialog."""
        if not self.current_project:
            return

        dialog = Adw.PreferencesDialog()
        dialog.set_title("Project Settings")

        page = Adw.PreferencesPage()
        dialog.add(page)

        # General group
        general_group = Adw.PreferencesGroup(title="General")
        page.add(general_group)

        # Name row
        name_row = Adw.EntryRow(title="Name")
        name_row.set_text(self.current_project.name)
        general_group.add(name_row)

        # Base URL row
        url_row = Adw.EntryRow(title="Base URL")
        url_row.set_text(self.current_project.base_url)
        general_group.add(url_row)

        # Danger zone
        danger_group = Adw.PreferencesGroup(title="Danger Zone")
        page.add(danger_group)

        delete_row = Adw.ActionRow(title="Delete Project", subtitle="This cannot be undone")
        delete_btn = Gtk.Button(label="Delete")
        delete_btn.add_css_class("destructive-action")
        delete_btn.set_valign(Gtk.Align.CENTER)
        delete_row.add_suffix(delete_btn)
        danger_group.add(delete_row)

        def on_delete(btn):
            self.current_project.delete(self.conn)
            self.current_project = None
            self._refresh_projects()
            dialog.close()
            # Reset to placeholder
            self.paned.set_end_child(Adw.StatusPage(
                title="Select a Project",
                description="Choose a project from the sidebar or create a new one",
                icon_name="folder-symbolic"
            ))

        delete_btn.connect("clicked", on_delete)

        def on_close(d):
            if self.current_project:
                self.current_project.name = name_row.get_text()
                self.current_project.base_url = url_row.get_text()
                self.current_project.save(self.conn)
                self._refresh_projects()
                self._update_project_header()

        dialog.connect("closed", on_close)
        dialog.present(self)
```

**Step 3: Call `_update_project_header` when project is selected**

Add at the end of `_on_project_selected`:

```python
        self._update_project_header()
```

**Step 4: Run to verify project settings work**

Run: `source .venv/bin/activate && python api_ui.py`
Expected: Create project, click gear icon, edit name/URL, close dialog to save. Delete project removes it.

**Step 5: Commit**

```bash
git add api_ui.py
git commit -m "feat: add project settings dialog with edit and delete"
```

---

## Task 9: Copy Actions and Polish

**Files:**
- Modify: `api_ui.py`

**Step 1: Add copy buttons to response area**

In `_create_request_tab`, update the response section to add copy buttons. After creating `self.response_status`, add:

```python
        # Spacer
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        self.response_status.append(spacer)

        # Copy response button
        copy_response_btn = Gtk.Button(icon_name="edit-copy-symbolic")
        copy_response_btn.add_css_class("flat")
        copy_response_btn.set_tooltip_text("Copy Response")
        copy_response_btn.connect("clicked", self._on_copy_response)
        self.response_status.append(copy_response_btn)

        # Copy as cURL button
        copy_curl_btn = Gtk.Button(label="cURL")
        copy_curl_btn.add_css_class("flat")
        copy_curl_btn.set_tooltip_text("Copy as cURL")
        copy_curl_btn.connect("clicked", self._on_copy_curl)
        self.response_status.append(copy_curl_btn)
```

**Step 2: Add copy methods**

Add these methods to `ApiUiWindow`:

```python
    def _on_copy_response(self, button):
        """Copy response body to clipboard."""
        buffer = self.response_formatted.get_buffer()
        text = buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), False)
        clipboard = self.get_clipboard()
        clipboard.set(text)

    def _on_copy_curl(self, button):
        """Copy request as cURL command."""
        if not self.current_project or not self.session_history:
            return

        entry = self.session_history[-1]
        parts = ["curl"]

        if entry.method != "GET":
            parts.append(f"-X {entry.method}")

        for key, value in entry.request_headers.items():
            parts.append(f"-H '{key}: {value}'")

        if entry.request_body:
            escaped_body = entry.request_body.replace("'", "'\\''")
            parts.append(f"-d '{escaped_body}'")

        parts.append(f"'{entry.url}'")

        curl_cmd = " \\\n  ".join(parts)
        clipboard = self.get_clipboard()
        clipboard.set(curl_cmd)
```

**Step 3: Add CSS for status colors**

Add a method to load CSS and call it in `__init__`:

```python
    def _load_css(self):
        """Load custom CSS."""
        css = b"""
        .success { color: #2ec27e; }
        .warning { color: #e5a50a; }
        .error { color: #c01c28; }
        .sidebar { background: alpha(@window_bg_color, 0.97); }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_display(
            self.get_display(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
```

Call `self._load_css()` at the end of `__init__`.

**Step 4: Run final verification**

Run: `source .venv/bin/activate && python api_ui.py`
Expected: Full working app with copy buttons, colored status codes, clean styling.

**Step 5: Commit**

```bash
git add api_ui.py
git commit -m "feat: add copy actions and visual polish"
```

---

## Task 10: Desktop Entry and Final Cleanup

**Files:**
- Create: `api-ui.desktop`

**Step 1: Create desktop entry**

```ini
[Desktop Entry]
Name=API UI
Comment=A clean API client for Linux
Exec=python3 /home/matty/Code/api-ui/api_ui.py
Icon=network-transmit-receive
Terminal=false
Type=Application
Categories=Development;Network;
Keywords=api;rest;http;client;postman;
```

**Step 2: Make main script executable**

Run: `chmod +x api_ui.py`

**Step 3: Commit**

```bash
git add api-ui.desktop api_ui.py
git commit -m "chore: add desktop entry and make script executable"
```

---

## Summary

The implementation creates a clean, single-file GTK 4 API client with:
- Project-based organization with SQLite persistence
- Request builder with headers, query params, and JSON body
- OAuth2 client credentials with semi-automatic token refresh
- API key header authentication
- Session history (in-memory)
- Saved requests (persisted)
- Pretty-printed and raw response views
- Copy response and cURL actions
- Native Libadwaita styling following system theme
