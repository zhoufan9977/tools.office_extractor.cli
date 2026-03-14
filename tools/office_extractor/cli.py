#!/usr/bin/env python3
import argparse
import os
import sys
import json
import logging
from pathlib import Path
from typing import Optional

from .extractor import BaseExtractor, ExtractorFactory, WebExtractor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def should_skip(path: str) -> bool:
    """Check if file should be skipped."""
    filename = os.path.basename(path)
    # Skip Office temporary files
    if filename.startswith("~$"):
        return True
    # Skip hidden files
    if filename.startswith("."):
        return True
    # Skip already extracted .txt files
    if filename.endswith(".txt"):
        return True
    # Skip generated PDF files to avoid re-converting outputs
    if filename.endswith(".pdf"):
        return True
    return False


def extract_file(
    input_path: str,
    output_path: str,
    cookie_file: Optional[str] = None
) -> bool:
    """Extract content from a single file or URL.

    Returns True on success, False on failure.
    """
    try:
        if input_path.startswith("http://") or input_path.startswith("https://"):
            # Web URL
            extractor = WebExtractor(cookie_file=cookie_file)
            content = extractor.extract(input_path)
        else:
            # Local file
            extractor = ExtractorFactory.get_extractor(input_path)
            if extractor is None:
                logger.warning(f"No extractor available for {input_path}")
                return False
            content = extractor.extract(input_path)

        # Ensure output directory exists
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

        logger.info(f"Extracted: {input_path} -> {output_path} ({len(content)} chars)")
        return True

    except Exception as e:
        logger.error(f"Failed to extract {input_path}: {e}")
        return False


def extract_directory(
    input_dir: str,
    output_path: str,
    output_format: str = "txt",
    cookie_file: Optional[str] = None
) -> int:
    """Extract all supported files recursively from directory.

    Returns number of successfully extracted files.
    """
    input_dir = os.path.abspath(input_dir)
    success_count = 0
    supported_exts = ExtractorFactory.supported_extensions()

    if output_format == "jsonl":
        # Output to a single JSON Lines file
        output_file = os.path.abspath(output_path)
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        out_f = open(output_file, "w", encoding="utf-8")
    else:
        # Output to directory, mirror structure
        output_dir = os.path.abspath(output_path)

    for root, dirs, files in os.walk(input_dir):
        for filename in files:
            ext = os.path.splitext(filename)[1].lower()
            if ext not in supported_exts:
                continue

            file_path = os.path.join(root, filename)
            if should_skip(file_path):
                continue

            rel_path = os.path.relpath(file_path, input_dir)

            if output_format == "jsonl":
                extractor = ExtractorFactory.get_extractor(file_path)
                if extractor is None:
                    continue
                try:
                    content = extractor.extract(file_path)
                    json.dump({
                        "file_path": rel_path,
                        "full_path": file_path,
                        "content": content
                    }, out_f, ensure_ascii=False)
                    out_f.write("\n")
                    success_count += 1
                    logger.info(f"Extracted: {rel_path} ({len(content)} chars)")
                except Exception as e:
                    logger.error(f"Failed to extract {rel_path}: {e}")
            else:
                # txt format - output as .txt file
                output_file_path = os.path.join(
                    output_dir,
                    rel_path + ".txt"
                )
                if extract_file(file_path, output_file_path, cookie_file=cookie_file):
                    success_count += 1

    if output_format == "jsonl":
        out_f.close()
        logger.info(f"Wrote {success_count} entries to {output_path}")
    else:
        logger.info(f"Extracted {success_count} files to {output_path}")

    return success_count


def convert_md_to_pdf_directory(
    input_dir: str,
    output_dir: str,
    css_path: Optional[str] = None
) -> int:
    """Convert all .md files recursively from input directory to PDF.

    Returns number of successfully converted files.
    """
    from .converter import MarkdownPdfConverter
    input_dir = os.path.abspath(input_dir)
    output_dir = os.path.abspath(output_dir)
    success_count = 0
    converter = MarkdownPdfConverter(css_path=css_path)

    for root, dirs, files in os.walk(input_dir):
        for filename in files:
            ext = os.path.splitext(filename)[1].lower()
            if ext not in [".md", ".markdown"]:
                continue

            file_path = os.path.join(root, filename)
            if should_skip(file_path):
                continue

            rel_path = os.path.relpath(file_path, input_dir)
            output_file_path = os.path.join(
                output_dir,
                os.path.splitext(rel_path)[0] + ".pdf"
            )

            if converter.convert(file_path, output_file_path):
                success_count += 1

    logger.info(f"Done. Converted {success_count} markdown files to PDF in {output_dir}")
    return success_count


def main():
    parser = argparse.ArgumentParser(
        description="Extract text from documents (Office + web URLs) for RAG"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # extract-file command
    parser_extract = subparsers.add_parser("extract-file", help="Extract single file/URL")
    parser_extract.add_argument("input", help="Input file path or URL")
    parser_extract.add_argument("output", help="Output text file path")
    parser_extract.add_argument("--cookie", help="Cookie file for authentication")

    # extract-url command
    parser_url = subparsers.add_parser("extract-url", help="Extract from URL")
    parser_url.add_argument("url", help="URL to extract")
    parser_url.add_argument("output", help="Output text file path")
    parser_url.add_argument("--cookie", help="Cookie file for authentication")

    # extract-dir command
    parser_dir = subparsers.add_parser("extract-dir", help="Extract all files from directory")
    parser_dir.add_argument("input_dir", help="Input directory")
    parser_dir.add_argument("output", help="Output directory or JSON Lines file")
    parser_dir.add_argument(
        "--format",
        choices=["txt", "jsonl"],
        default="txt",
        help="Output format: txt (split files) or jsonl (single index file)"
    )
    parser_dir.add_argument("--cookie", help="Cookie file for web extraction")

    # md-to-pdf command
    parser_md = subparsers.add_parser("md-to-pdf", help="Convert Markdown file to PDF")
    parser_md.add_argument("input", help="Input Markdown file path")
    parser_md.add_argument("output", help="Output PDF file path")
    parser_md.add_argument("--css", help="Custom CSS file path (optional)")

    # md-to-pdf-dir command
    parser_md_dir = subparsers.add_parser("md-to-pdf-dir", help="Convert all Markdown files in directory to PDF")
    parser_md_dir.add_argument("input_dir", help="Input directory containing .md files")
    parser_md_dir.add_argument("output_dir", help="Output directory for PDF files")
    parser_md_dir.add_argument("--css", help="Custom CSS file path (optional)")

    args = parser.parse_args()

    if args.command == "extract-file":
        success = extract_file(args.input, args.output, cookie_file=args.cookie)
        sys.exit(0 if success else 1)
    elif args.command == "extract-url":
        success = extract_file(args.url, args.output, cookie_file=args.cookie)
        sys.exit(0 if success else 1)
    elif args.command == "extract-dir":
        count = extract_directory(
            args.input_dir,
            args.output,
            output_format=args.format,
            cookie_file=args.cookie
        )
        logger.info(f"Done. Extracted {count} files.")
        sys.exit(0)
    elif args.command == "md-to-pdf":
        from .converter import MarkdownPdfConverter
        converter = MarkdownPdfConverter(css_path=args.css)
        success = converter.convert(args.input, args.output)
        sys.exit(0 if success else 1)
    elif args.command == "md-to-pdf-dir":
        count = convert_md_to_pdf_directory(
            args.input_dir,
            args.output_dir,
            css_path=args.css
        )
        sys.exit(0 if count > 0 else 1)


if __name__ == "__main__":
    main()