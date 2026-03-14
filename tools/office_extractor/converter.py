#!/usr/bin/env python3
import os
import logging
import markdown
from typing import Optional
from importlib.resources import files

from weasyprint import HTML

logger = logging.getLogger(__name__)


class MarkdownPdfConverter:
    """Convert Markdown files to PDF with beautiful styling.

    Args:
        css_path: Optional custom CSS file path. If None, uses built-in default CSS.
    """

    DEFAULT_CSS = "templates.default.css"

    def __init__(self, css_path: Optional[str] = None):
        self.css_content = self._load_css(css_path)

    def _load_css(self, css_path: Optional[str]) -> str:
        """Load CSS - either custom from file or built-in default."""
        if css_path and os.path.exists(css_path):
            try:
                with open(css_path, "r", encoding="utf-8") as f:
                    css = f.read()
                logger.info(f"Loaded custom CSS from {css_path}")
                return css
            except Exception as e:
                logger.warning(f"Failed to load custom CSS from {css_path}: {e}, falling back to default")

        # Load default CSS from package data
        try:
            from . import templates
            css = files(templates).joinpath("default.css").read_text(encoding="utf-8")
            return css
        except Exception as e:
            logger.error(f"Failed to load default CSS: {e}")
            raise

    def convert(self, md_path: str, pdf_path: str) -> bool:
        """Convert Markdown file to PDF.

        Args:
            md_path: Input Markdown file path
            pdf_path: Output PDF file path

        Returns:
            True if conversion succeeded, False otherwise
        """
        try:
            # Read Markdown
            with open(md_path, "r", encoding="utf-8") as f:
                md_content = f.read()

            # Convert Markdown to HTML
            html_content = markdown.markdown(
                md_content,
                extensions=['tables', 'fenced_code', 'codehilite', 'toc']
            )

            # Wrap in full HTML document
            full_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>{os.path.basename(md_path)}</title>
<style>
{self.css_content}
</style>
</head>
<body>
{html_content}
</body>
</html>
"""

            # Ensure output directory exists
            os.makedirs(os.path.dirname(os.path.abspath(pdf_path)), exist_ok=True)

            # Generate PDF
            HTML(string=full_html).write_pdf(pdf_path)

            logger.info(f"Converted: {md_path} -> {pdf_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to convert {md_path} to PDF: {e}")
            return False