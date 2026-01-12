#!/usr/bin/env python3
"""API UI - A clean API client for Linux."""

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

# Database location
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

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, project_id: int) -> Optional["Project"]:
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
        win = self.get_active_window()
        if win is None:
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


if __name__ == "__main__":
    main()
