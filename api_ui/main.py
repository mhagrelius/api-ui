"""Entry point for API UI."""

import sys
import asyncio

import qasync
from PySide6.QtWidgets import QApplication

from .database import init_db
from .ui.main_window import MainWindow
from .ui.theme import ADWAITA_DARK


def main() -> int:
    """Main entry point."""
    app = QApplication(sys.argv)
    app.setApplicationName("API UI")
    app.setStyle("Fusion")
    app.setStyleSheet(ADWAITA_DARK.generate_stylesheet())

    # Set up async event loop
    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)

    # Initialize database
    conn = init_db()

    # Create and show main window
    window = MainWindow(conn)
    window.show()

    # Connect cleanup on quit
    app.aboutToQuit.connect(lambda: conn.close())

    # Run the event loop
    with loop:
        try:
            loop.run_forever()
        except KeyboardInterrupt:
            pass

    return 0


if __name__ == "__main__":
    sys.exit(main())
