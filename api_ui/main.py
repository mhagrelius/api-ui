"""Entry point for API UI."""

import sys
import asyncio

import qasync
from PySide6.QtWidgets import QApplication

from .database import init_db
from .ui.main_window import MainWindow


def main():
    """Main entry point."""
    app = QApplication(sys.argv)
    app.setApplicationName("API UI")
    app.setStyle("Fusion")

    # Set up async event loop
    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)

    # Initialize database
    conn = init_db()

    # Create and show main window
    window = MainWindow(conn)
    window.show()

    # Run event loop
    with loop:
        loop.run_forever()

    # Cleanup
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
