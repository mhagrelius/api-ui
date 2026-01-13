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
