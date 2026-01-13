# API UI

A clean, cross-platform API client built with PySide6. Features an Adwaita Dark theme with a purple accent, designed to feel native on GNOME desktops.

## Features

- **Project Management**: Organize API endpoints by project with custom base URLs
- **Request Builder**: Support for GET, POST, PUT, PATCH, DELETE methods
- **Authentication**: API Key and OAuth2 Client Credentials support with automatic token refresh
- **Request History**: Track requests within your session
- **Saved Requests**: Save and reuse common requests per project
- **Response Viewer**: Formatted JSON with syntax highlighting, raw view, and response headers
- **Export**: Copy responses or generate cURL commands

## Installation

### From Source

Requires Python 3.10+

```bash
# Clone the repository
git clone https://github.com/mhagrelius/api-ui.git
cd api-ui

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e .

# Run
api-ui
```

### Using pip

```bash
pip install -e git+https://github.com/mhagrelius/api-ui.git#egg=api-ui
api-ui
```

## Usage

1. **Create a Project**: Click the + button in the Projects section
2. **Configure Project**: Click the settings icon to set the base URL
3. **Set Up Auth** (optional): Go to the Auth tab to configure API Key or OAuth2
4. **Build Request**: Select method, enter path, add headers/params/body as needed
5. **Send**: Click Send to execute the request
6. **Save Request** (optional): Click the save icon in Saved Requests to store for later

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run directly
python -m api_ui.main

# Build standalone executable
pyinstaller api_ui.spec
```

## Data Storage

API UI stores project data in `~/.local/share/api-ui/api-ui.db`. This includes:
- Project configurations
- Saved requests
- Authentication settings (stored locally, not encrypted)

## License

MIT
