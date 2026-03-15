#!/usr/bin/env python3
import os
import logging
import markdown
from typing import Optional
from importlib.resources import files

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

    def generate_html(self, md_path: str, html_path: str) -> bool:
        """Generate HTML file from Markdown (for manual PDF conversion via browser).

        Args:
            md_path: Input Markdown file path
            html_path: Output HTML file path

        Returns:
            True if succeeded, False otherwise
        """
        try:
            # Read Markdown
            with open(md_path, "r", encoding="utf-8") as f:
                md_content = f.read()

            # Convert Markdown to HTML with all extensions enabled
            html_content = markdown.markdown(
                md_content,
                extensions=['tables', 'fenced_code', 'codehilite', 'toc', 'extra']
            )

            # Wrap in full HTML document with print styles
            full_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{os.path.basename(md_path)}</title>
<style>
{self.css_content}

/* Print optimization for PDF export from browser */
@media print {{
    body {{
        font-size: 14px;
    }}
    @page {{
        size: A4;
        margin: 1in;
    }}
    a {{
        color: black !important;
        text-decoration: underline !important;
    }}
}}
</style>
</head>
<body>
{html_content}
</body>
</html>
"""

            # Ensure output directory exists
            os.makedirs(os.path.dirname(os.path.abspath(html_path)), exist_ok=True)

            # Write HTML
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(full_html)

            logger.info(f"Generated HTML: {md_path} -> {html_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to generate HTML from {md_path}: {e}")
            return False

    def _convert_with_playwright(self, md_path: str, pdf_path: str) -> bool:
        """Convert to PDF using Playwright with system Chrome/Edge."""
        try:
            from playwright.sync_api import sync_playwright

            # First generate complete HTML
            if pdf_path.lower().endswith('.pdf'):
                temp_html_path = pdf_path[:-4] + '.tmp.html'
            else:
                temp_html_path = pdf_path + '.tmp.html'

            if not self.generate_html(md_path, temp_html_path):
                return False

            file_url = f'file://{os.path.abspath(temp_html_path)}'

            with sync_playwright() as p:
                # Try to find existing system Chrome/Edge
                browser = None
                possible_browsers = [
                    # Chrome
                    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
                    r'C:\Users\Lenovo\AppData\Local\Google\Chrome\Application\chrome.exe',
                    # Edge
                    r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
                    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
                ]

                for browser_path in possible_browsers:
                    if os.path.exists(browser_path):
                        browser = p.chromium.launch(
                            executable_path=browser_path,
                            headless=True
                        )
                        break

                # If no system browser found, let playwright use its downloaded one
                if not browser:
                    browser = p.chromium.launch(headless=True)

                page = browser.new_page()
                page.goto(file_url, wait_until='load')
                page.pdf(
                    path=pdf_path,
                    format='A4',
                    margin={
                        'top': '1in',
                        'bottom': '1in',
                        'left': '1in',
                        'right': '1in',
                    },
                    print_background=True,
                )
                browser.close()

            # Cleanup temp file
            if os.path.exists(temp_html_path):
                os.remove(temp_html_path)

            logger.info(f"Converted with Playwright: {md_path} -> {pdf_path}")
            return True

        except Exception as e:
            logger.error(f"Playwright conversion failed: {e}")
            return False

    def convert(self, md_path: str, pdf_path: str) -> bool:
        """Convert Markdown file to PDF.

        Priority:
        1. WeasyPrint if available
        2. Playwright with system Chrome if available
        3. Fallback to generate HTML file

        Args:
            md_path: Input Markdown file path
            pdf_path: Output PDF file path

        Returns:
            True if conversion succeeded, False otherwise
        """
        # 1. Try WeasyPrint first
        weasyprint_available = False
        try:
            from weasyprint import HTML
            weasyprint_available = True
        except Exception as e:
            logger.debug(f"WeasyPrint not available: {e}")

        if weasyprint_available:
            try:
                from weasyprint import HTML

                with open(md_path, "r", encoding="utf-8") as f:
                    md_content = f.read()

                html_content = markdown.markdown(
                    md_content,
                    extensions=['tables', 'fenced_code', 'codehilite', 'toc', 'extra']
                )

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

                os.makedirs(os.path.dirname(os.path.abspath(pdf_path)), exist_ok=True)
                HTML(string=full_html).write_pdf(pdf_path)
                logger.info(f"Converted with WeasyPrint: {md_path} -> {pdf_path}")
                return True
            except Exception as e:
                logger.warning(f"WeasyPrint conversion failed: {e}")

        # 2. Try Playwright
        playwright_available = False
        try:
            from playwright.sync_api import sync_playwright
            playwright_available = True
        except ImportError:
            logger.debug("Playwright not installed")

        if playwright_available:
            success = self._convert_with_playwright(md_path, pdf_path)
            if success:
                return True
            logger.warning("Playwright conversion failed")

        # 3. Fallback to HTML
        if pdf_path.lower().endswith('.pdf'):
            html_path = pdf_path[:-4] + '.html'
        else:
            html_path = pdf_path + '.html'

        success = self.generate_html(md_path, html_path)
        if success:
            logger.info(
                f"All PDF engines failed, generated HTML at {html_path}. "
                f"Open in browser and Ctrl+P -> 'Save as PDF' to get final PDF."
            )
        return success
