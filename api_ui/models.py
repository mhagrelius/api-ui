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
