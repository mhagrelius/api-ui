# PySide6 Cross-Platform Rewrite Design

## Goal

Convert API UI from GTK4/libadwaita (Linux-only) to PySide6 for true cross-platform support, enabling single-file executables for Linux, Windows, and macOS.

## What Changes vs What Stays

### Unchanged (business logic)
- `init_db()` and all SQLite operations
- Dataclass models: `Project`, `SavedRequest`, `HistoryEntry`, `TokenInfo`
- `HttpClient` class with OAuth2 token management
- All async HTTP request logic with `httpx`

### Rewritten (UI layer)
- `APIClientWindow` class → new PySide6 implementation
- All `Gtk.*` widgets → `PySide6.QtWidgets.*` equivalents
- `GtkSourceView` → `QPlainTextEdit` with `QSyntaxHighlighter` for JSON
- `Adw.Application` → `QApplication`
- CSS styling → Qt stylesheets (QSS)

### New additions
- `pyproject.toml` for modern Python packaging
- PyInstaller spec file for building executables
- GitHub Actions workflow to build for all 3 platforms

## File Structure

```
api-ui/
├── api_ui/
│   ├── __init__.py
│   ├── main.py          # Entry point
│   ├── models.py        # Dataclasses (extracted)
│   ├── database.py      # SQLite logic (extracted)
│   ├── http_client.py   # HttpClient class (extracted)
│   └── ui/
│       ├── __init__.py
│       ├── main_window.py
│       ├── widgets.py
│       └── syntax.py    # JSON highlighter
├── pyproject.toml
├── requirements.txt
└── api_ui.spec          # PyInstaller config
```

## Widget Mapping

| GTK4 | PySide6 | Notes |
|------|---------|-------|
| `Adw.ApplicationWindow` | `QMainWindow` | Main window container |
| `Gtk.Paned` | `QSplitter` | Resizable sidebar/content split |
| `Gtk.Box` | `QVBoxLayout` / `QHBoxLayout` | Container layouts |
| `Gtk.ListBox` | `QListWidget` | Projects, requests, history lists |
| `Gtk.Notebook` | `QTabWidget` | Request/Response tabs |
| `Gtk.Entry` | `QLineEdit` | Text inputs |
| `Gtk.DropDown` | `QComboBox` | Method selector, auth type |
| `Gtk.Button` | `QPushButton` | All buttons |
| `Gtk.Label` | `QLabel` | Text labels |
| `Gtk.TextView` | `QPlainTextEdit` | Response body display |
| `Gtk.PasswordEntry` | `QLineEdit` + `setEchoMode` | Secret fields |
| `Gtk.ScrolledWindow` | `QScrollArea` | Scrollable containers |
| `GtkSourceView` | `QPlainTextEdit` + `QSyntaxHighlighter` | JSON body editor |
| `Gtk.Separator` | `QFrame` with line style | Visual dividers |
| `Adw.HeaderBar` | `QMenuBar` or custom toolbar | App header |

## Async Handling

Use `qasync` to bridge Qt's event loop with asyncio:

```python
import qasync

@qasync.asyncSlot()
async def on_send_clicked(self):
    result = await self.http_client.make_request(...)
    self.update_response(result)

def main():
    app = QApplication(sys.argv)
    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)

    window = MainWindow()
    window.show()

    with loop:
        loop.run_forever()
```

## Dependencies

### Runtime
```
PySide6>=6.6.0
httpx[http2]>=0.27.0
qasync>=0.27.0
```

### Development
```
pyinstaller>=6.0.0
```

## Packaging

### PyInstaller spec
```python
a = Analysis(
    ['api_ui/main.py'],
    datas=[],
    hiddenimports=['PySide6.QtSvg'],
)
exe = EXE(
    a,
    name='API-UI',
    console=False,
    onefile=True,
    icon='icon.ico',
)
```

### Output per platform
| Platform | Output | Size |
|----------|--------|------|
| Linux | `API-UI` executable | ~50MB |
| Windows | `API-UI.exe` | ~60MB |
| macOS | `API-UI.app` bundle | ~70MB |

### GitHub Actions
Automated builds on release for all 3 platforms using matrix strategy.

## Implementation Phases

### Phase 1: Extract business logic
- Split `api_ui.py` into `models.py`, `database.py`, `http_client.py`
- Ensure existing GTK app still works with extracted modules

### Phase 2: Build PySide6 UI
- Create `ui/main_window.py` with the same layout
- Implement all widgets using the mapping above
- Wire up signals/slots to existing business logic

### Phase 3: Styling & polish
- Add JSON syntax highlighting
- Apply QSS theme for consistent look
- Test on all platforms

### Phase 4: Packaging
- Create `pyproject.toml` and PyInstaller spec
- Set up GitHub Actions for automated builds
- Test executables on Linux, Windows, macOS
