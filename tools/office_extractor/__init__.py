"""Document content extractor for RAG knowledge base building + Markdown to PDF conversion.

Supports: docx, pptx, xlsx, md, web URL (with cookie auth for private docs), markdown to PDF conversion.
"""

__version__ = "0.2.0"

from .extractor import (
    BaseExtractor,
    DocxExtractor,
    PptxExtractor,
    XlsxExtractor,
    WebExtractor,
    ExtractorFactory,
    MarkdownExtractor,
)

__all__ = [
    "BaseExtractor",
    "DocxExtractor",
    "PptxExtractor",
    "XlsxExtractor",
    "WebExtractor",
    "ExtractorFactory",
    "MarkdownExtractor",
    "MarkdownPdfConverter",
]


def __getattr__(name):
    """Lazy import MarkdownPdfConverter to avoid hard dependency on WeasyPrint."""
    if name == "MarkdownPdfConverter":
        from .converter import MarkdownPdfConverter
        return MarkdownPdfConverter
    raise AttributeError(f"module {__name__} has no attribute {name}")
