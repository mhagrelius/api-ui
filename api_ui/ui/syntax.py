"""JSON syntax highlighting for PySide6."""

import re
from PySide6.QtCore import Qt
from PySide6.QtGui import QSyntaxHighlighter, QTextCharFormat, QColor, QFont


class JsonHighlighter(QSyntaxHighlighter):
    """Syntax highlighter for JSON."""

    def __init__(self, parent=None):
        super().__init__(parent)

        # Define formats
        self.formats = {}

        # String format (green)
        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#2ec27e"))
        self.formats["string"] = string_format

        # Number format (blue)
        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#1c71d8"))
        self.formats["number"] = number_format

        # Keywords (orange) - true, false, null
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#e5a50a"))
        self.formats["keyword"] = keyword_format

        # Property names (purple)
        property_format = QTextCharFormat()
        property_format.setForeground(QColor("#9141ac"))
        self.formats["property"] = property_format

        # Define patterns
        self.patterns = [
            # Property names (before colon)
            (re.compile(r'"([^"\\]|\\.)*"\s*(?=:)'), "property"),
            # String values
            (re.compile(r'"([^"\\]|\\.)*"'), "string"),
            # Numbers
            (re.compile(r'\b-?\d+\.?\d*([eE][+-]?\d+)?\b'), "number"),
            # Keywords
            (re.compile(r'\b(true|false|null)\b'), "keyword"),
        ]

    def highlightBlock(self, text: str):
        """Apply highlighting to a block of text."""
        for pattern, format_name in self.patterns:
            for match in pattern.finditer(text):
                start = match.start()
                length = match.end() - start
                self.setFormat(start, length, self.formats[format_name])
