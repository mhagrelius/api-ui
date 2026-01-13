"""JSON syntax highlighting for PySide6."""

import re
from PySide6.QtCore import Qt
from PySide6.QtGui import QSyntaxHighlighter, QTextCharFormat, QColor, QFont


class JsonHighlighter(QSyntaxHighlighter):
    """Syntax highlighter for JSON."""

    def __init__(self, parent=None):
        super().__init__(parent)

        # Define formats (colors optimized for dark background)
        self.formats = {}

        # String format (green)
        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#33d17a"))
        self.formats["string"] = string_format

        # Number format (yellow)
        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#f9f06b"))
        self.formats["number"] = number_format

        # Keywords (blue) - true, false, null
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#62a0ea"))
        self.formats["keyword"] = keyword_format

        # Property names (purple-pink)
        property_format = QTextCharFormat()
        property_format.setForeground(QColor("#c061cb"))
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
