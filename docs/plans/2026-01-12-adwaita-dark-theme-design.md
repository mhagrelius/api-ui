# Adwaita Dark Theme Design

## Overview

Add a theming system with Adwaita Dark as the default theme, purple accent color, and GNOME system icons.

## Theme Architecture

New file `api_ui/ui/theme.py` with a `Theme` dataclass:

```python
@dataclass
class Theme:
    name: str
    # Backgrounds
    bg_primary: str      # Main window background
    bg_secondary: str    # Sidebar, cards
    bg_tertiary: str     # Input fields, hover states

    # Text
    fg_primary: str      # Main text
    fg_secondary: str    # Muted/secondary text
    fg_disabled: str     # Disabled state

    # Accent
    accent: str          # Primary accent (purple)
    accent_hover: str    # Accent hover state
    accent_fg: str       # Text on accent background

    # Semantic
    success: str         # Green for 2xx
    warning: str         # Yellow for 4xx
    error: str           # Red for 5xx/errors

    # Borders
    border: str          # Subtle borders
    border_focus: str    # Focus ring
```

## Color Values

```python
ADWAITA_DARK = Theme(
    name="Adwaita Dark",
    bg_primary="#242424",
    bg_secondary="#303030",
    bg_tertiary="#383838",
    fg_primary="#ffffff",
    fg_secondary="#9a9996",
    fg_disabled="#5e5c64",
    accent="#9141ac",
    accent_hover="#a35bc4",
    accent_fg="#ffffff",
    success="#2ec27e",
    warning="#e5a50a",
    error="#c01c28",
    border="#454545",
    border_focus="#9141ac",
)
```

## Stylesheet Generation

`Theme.generate_stylesheet()` method produces Qt stylesheet with:
- 6px border-radius (matches Adwaita)
- Purple focus rings
- Accent background for primary action buttons via `QPushButton[accent="true"]`
- Proper styling for QListWidget, QLineEdit, QPlainTextEdit, QComboBox, QTabWidget

## Icons

Use `QIcon.fromTheme()` with `-symbolic` suffix for monochrome icons:

| Location | Icon Name |
|----------|-----------|
| Add project | `list-add-symbolic` |
| Save request | `document-save-symbolic` |
| Clear history | `edit-clear-symbolic` |
| Settings | `emblem-system-symbolic` |
| Copy response | `edit-copy-symbolic` |
| Copy cURL | `edit-copy-symbolic` |
| Send request | `send-to-symbolic` |

Helper function:
```python
def icon(name: str) -> QIcon:
    return QIcon.fromTheme(name)
```

## Syntax Highlighting

Update `syntax.py` colors for dark background:

```python
SYNTAX_COLORS = {
    "key": "#c061cb",
    "string": "#33d17a",
    "number": "#f9f06b",
    "boolean": "#62a0ea",
    "null": "#9a9996",
}
```

## Application

In `main.py`:
```python
app.setStyleSheet(ADWAITA_DARK.generate_stylesheet())
```

Keep Fusion as base style for better dark theme support.

## Files Changed

- `api_ui/ui/theme.py` - New file with Theme class and ADWAITA_DARK
- `api_ui/ui/main_window.py` - Replace inline styles, add icons to buttons
- `api_ui/ui/syntax.py` - Update colors for dark background
- `api_ui/main.py` - Apply theme stylesheet at startup
