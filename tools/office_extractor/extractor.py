import os
import re
import logging
from abc import ABC, abstractmethod
from typing import List, Optional

import mammoth
import markdown
from pptx import Presentation
from openpyxl import load_workbook
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class BaseExtractor(ABC):
    """Base interface for all content extractors."""

    @abstractmethod
    def extract(self, source_path: str) -> str:
        """Extract text content from source.

        Args:
            source_path: File path or URL

        Returns:
            Extracted text content
        """
        pass

    @staticmethod
    def clean_text(text: str) -> str:
        """Clean up extracted text - compress blank lines, trim whitespace."""
        # Replace multiple consecutive blank lines with one
        text = re.sub(r'\n\s*\n', '\n\n', text)
        # Trim leading/trailing whitespace
        text = text.strip()
        return text


class DocxExtractor(BaseExtractor):
    """Extract text from .docx files using mammoth."""

    def extract(self, file_path: str) -> str:
        try:
            with open(file_path, "rb") as f:
                result = mammoth.extract_raw_text(f)
            return self.clean_text(result.value)
        except Exception as e:
            logger.error(f"Failed to extract DOCX from {file_path}: {e}")
            raise


class PptxExtractor(BaseExtractor):
    """Extract text from .pptx files using python-pptx."""

    def extract(self, file_path: str) -> str:
        try:
            prs = Presentation(file_path)
            texts: List[str] = []

            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text_frame"):
                        for paragraph in shape.text_frame.paragraphs:
                            text = "".join(run.text for run in paragraph.runs)
                            if text.strip():
                                texts.append(text)

            content = "\n\n".join(texts)
            return self.clean_text(content)
        except Exception as e:
            logger.error(f"Failed to extract PPTX from {file_path}: {e}")
            raise


class XlsxExtractor(BaseExtractor):
    """Extract text from .xlsx files using openpyxl."""

    def extract(self, file_path: str) -> str:
        wb = None
        try:
            wb = load_workbook(filename=file_path, read_only=True, data_only=True)
            texts: List[str] = []

            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                texts.append(f"=== Sheet: {sheet_name} ===")

                for row in ws.iter_rows(values_only=True):
                    row_texts = [str(cell) for cell in row if cell is not None and str(cell).strip()]
                    if row_texts:
                        texts.append("\t".join(row_texts))

            content = "\n".join(texts)
            return self.clean_text(content)
        except Exception as e:
            logger.error(f"Failed to extract XLSX from {file_path}: {e}")
            raise
        finally:
            if wb is not None:
                wb.close()


class MarkdownExtractor(BaseExtractor):
    """Extract plain text from .md files by converting Markdown -> HTML -> plain text."""

    def extract(self, file_path: str) -> str:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                md_content = f.read()

            # Convert Markdown to HTML
            html = markdown.markdown(md_content, extensions=['tables', 'fenced_code', 'codehilite', 'toc'])

            # Extract plain text from HTML
            soup = BeautifulSoup(html, "html.parser")
            text = soup.get_text(separator="\n")

            return self.clean_text(text)
        except Exception as e:
            logger.error(f"Failed to extract Markdown from {file_path}: {e}")
            raise


class WebExtractor(BaseExtractor):
    """Extract text content from web URLs.

    Supports custom cookies for accessing authenticated/private documents.
    """

    def __init__(self, cookie_file: Optional[str] = None, headers: Optional[dict] = None):
        """
        Args:
            cookie_file: Path to text file containing cookie string
            headers: Additional HTTP headers
        """
        self.cookie_file = cookie_file
        self.headers = headers or {}

        # Default user-agent
        if "User-Agent" not in self.headers:
            self.headers["User-Agent"] = (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )

        self._cookies = {}
        if cookie_file and os.path.exists(cookie_file):
            self._load_cookies()

    def _load_cookies(self):
        """Load cookies from file."""
        try:
            with open(self.cookie_file, "r", encoding="utf-8") as f:
                cookie_str = f.read().strip()
            # Parse cookie string (format from browser copy)
            for part in cookie_str.split(";"):
                if "=" in part:
                    name, value = part.strip().split("=", 1)
                    self._cookies[name.strip()] = value.strip()
            logger.info(f"Loaded {len(self._cookies)} cookies from {self.cookie_file}")
        except Exception as e:
            logger.warning(f"Failed to load cookies from {self.cookie_file}: {e}")

    def extract(self, url: str) -> str:
        """Extract clean text content from URL."""
        try:
            response = requests.get(url, headers=self.headers, cookies=self._cookies, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Remove unwanted elements
            for tag in ["script", "style", "nav", "footer", "header", "aside", "iframe"]:
                for element in soup.find_all(tag):
                    element.decompose()

            # Remove elements likely to be ads/navigation by common classes
            unwanted_classes = [
                "ad", "ads", "advertisement", "banner", "menu", "navigation",
                "sidebar", "footer", "header", "comment", "comments"
            ]
            for cls in unwanted_classes:
                for element in soup.find_all(class_=re.compile(cls, re.I)):
                    element.decompose()

            # Get all text
            text = soup.get_text(separator="\n")
            return self.clean_text(text)
        except Exception as e:
            logger.error(f"Failed to extract web content from {url}: {e}")
            raise


class ExtractorFactory:
    """Factory to get the appropriate extractor based on file extension."""

    _extractors = {
        ".docx": DocxExtractor,
        ".docm": DocxExtractor,
        ".pptx": PptxExtractor,
        ".ppsx": PptxExtractor,
        ".xlsx": XlsxExtractor,
        ".xlsm": XlsxExtractor,
        ".md": MarkdownExtractor,
        ".markdown": MarkdownExtractor,
    }

    @classmethod
    def get_extractor(cls, file_path: str) -> Optional[BaseExtractor]:
        """Get extractor for a file based on extension.

        Returns None if no extractor available.
        """
        ext = os.path.splitext(file_path)[1].lower()
        extractor_cls = cls._extractors.get(ext)
        if extractor_cls:
            return extractor_cls()
        return None

    @classmethod
    def supported_extensions(cls) -> List[str]:
        """Return list of supported file extensions."""
        return list(cls._extractors.keys())
