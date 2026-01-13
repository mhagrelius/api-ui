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

        except httpx.TimeoutException as e:
            history_entry.error = f"Request timed out: {e}"
        except httpx.RequestError as e:
            history_entry.error = f"Request failed: {e}"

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
