"""Document content extractor for RAG knowledge base building.

Supports: docx, pptx, xlsx, web URL (with cookie auth for private docs).
"""

__version__ = "0.1.0"

from .extractor import BaseExtractor, ExtractorFactory, DocxExtractor, PptxExtractor, XlsxExtractor, WebExtractor
