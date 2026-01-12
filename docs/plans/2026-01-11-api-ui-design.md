# API UI Design

A clean, focused API client for Linux using GTK 4, Libadwaita, and Python.

## Core Decisions

- **Organization**: Project-based (each API is a project with its own auth, base URL, requests)
- **History**: Session-based (auto-save during session, clears on close, saved requests persist)
- **Storage**: SQLite database at `~/.local/share/api-ui/api-ui.db`
- **Layout**: Two-panel with tabs (sidebar + tabbed main area)
- **OAuth2**: Semi-automatic (auto-fetch/refresh with visibility and manual refresh option)
- **Response**: Pretty-printed by default, raw as secondary tab
- **Theming**: Libadwaita adaptive (follows system light/dark)
- **Architecture**: Single-file application for v1

## Data Model

### Project
| Field | Type | Description |
|-------|------|-------------|
| id | INTEGER PRIMARY KEY | Auto-increment |
| name | TEXT | Project display name |
| base_url | TEXT | Base URL (e.g., `https://api.example.com`) |
| auth_type | TEXT | `none`, `api_key`, `oauth2_client_credentials` |
| auth_config | TEXT | JSON blob with auth-specific fields |
| created_at | TEXT | ISO timestamp |
| updated_at | TEXT | ISO timestamp |

### SavedRequest
| Field | Type | Description |
|-------|------|-------------|
| id | INTEGER PRIMARY KEY | Auto-increment |
| project_id | INTEGER | Foreign key to Project |
| name | TEXT | Request display name |
| method | TEXT | GET, POST, PUT, PATCH, DELETE |
| path | TEXT | Path portion (e.g., `/users/{id}`) |
| headers | TEXT | JSON object |
| query_params | TEXT | JSON object |
| body | TEXT | Request body |
| created_at | TEXT | ISO timestamp |
| updated_at | TEXT | ISO timestamp |

### SessionHistory (in-memory only)
- request: method, url, headers, body
- response: status, headers, body, elapsed_ms
- timestamp

### TokenCache (in-memory only)
- project_id, access_token, expires_at
- Auto-refreshes when expired or within 30 seconds of expiry

## UI Layout

```
┌─────────────────────────────────────────────────────────┐
│  API UI                                        [−][□][×]│
├────────────────┬────────────────────────────────────────┤
│ Projects       │  ┌─────┬──────┬─────┐                  │
│ ┌────────────┐ │  │ Request │ Auth │                    │
│ │ Stripe API │ │  └─────┴──────┴─────┘                  │
│ │ GitHub API │ │  [GET ▾] [/users/me____________] [Send]│
│ │ + New...   │ │                                        │
│ └────────────┘ │  Headers  Query Params  Body           │
│                │  ┌──────────────────────────────────┐  │
│ Saved Requests │  │ Content-Type: application/json   │  │
│ ┌────────────┐ │  │ + Add header                     │  │
│ │ List users │ │  └──────────────────────────────────┘  │
│ │ Get user   │ │                                        │
│ │ Create...  │ │  ──────────── Response ─────────────   │
│ │ + New...   │ │  [200 OK] [423ms]    Formatted │ Raw   │
│ └────────────┘ │  ┌──────────────────────────────────┐  │
│                │  │ {                                │  │
│ Session History│  │   "id": 1,                       │  │
│ ┌────────────┐ │  │   "name": "John"                 │  │
│ │ GET /users │ │  │ }                                │  │
│ │ POST /auth │ │  └──────────────────────────────────┘  │
└────────────────┴────────────────────────────────────────┘
```

- **Left sidebar**: Project selector, saved requests, session history
- **Main tabs**: Request (builder) and Auth (project config)
- **Request sub-tabs**: Headers, Query Params, Body
- **Response area**: Status, timing, formatted/raw/headers toggle

## Authentication

### Auth Types

**None**: No authentication headers added.

**API Key**:
- Header Name (e.g., `X-API-Key`)
- Header Value
- Automatically added to every request

**OAuth2 Client Credentials**:
- Token URL
- Client ID
- Client Secret
- Scope (optional)
- Client auth method: Basic auth header or POST body

### Token Management

Display shows:
- Current token (truncated, with copy button)
- Expiry time
- Status indicator (valid/expired/error)
- Manual refresh button

Auto-refresh logic:
1. Check token before each request
2. Refresh if missing or expires within 30 seconds
3. POST to token URL with `grant_type=client_credentials`
4. Attach as `Authorization: Bearer <token>`

## Request Flow

1. Build URL: `base_url + path + ?query_params`
2. Collect headers: project auth + request headers
3. Ensure OAuth2 token is fresh (if applicable)
4. Execute via httpx (async, non-blocking)
5. Show spinner during request
6. Populate response area
7. Add to session history

### Request Preview

Shows exact request that will be/was sent:
```
GET /users/123?include=profile HTTP/1.1
Host: api.example.com
Authorization: Bearer eyJhbG...
Content-Type: application/json
```

## Response Handling

**Status Bar**: `[200 OK] [423ms] [1.2 KB]` with color coding (2xx green, 4xx orange, 5xx red)

**View Modes**:
- **Formatted**: Pretty-printed JSON with syntax highlighting
- **Raw**: Exact bytes, no formatting
- **Headers**: Response headers as key-value list

**Actions**:
- Copy response body
- Copy as cURL

**Error States**:
- Connection errors: Red banner with message
- SSL errors: Certificate details
- Empty state: Hint text before first request

## Technical Stack

### System Packages (Fedora)
```bash
sudo dnf install gtk4-devel libadwaita-devel python3-gobject gtksourceview5-devel
```

### Python Packages
```
httpx[http2]
```

### File Structure
```
api-ui/
├── .venv/
├── api_ui.py           # Main application
├── requirements.txt
├── api-ui.desktop
└── docs/plans/
```

### Key Libraries
- `Gtk 4.0` - Widgets and layout
- `Adw 1` - Adaptive styling
- `GtkSource 5` - Syntax highlighting
- `httpx` - Async HTTP
- `sqlite3` - Database (built-in)

## Running

```bash
source .venv/bin/activate
python api_ui.py
```
