"""Command-line interface wrapping :class:`pdf2text.converter.PDFToTextConverter`."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .converter import PDFToTextConverter
from . import __version__

__all__ = ["main", "build_parser"]

# ---------------------------------------------------------------------------
# Logging helpers
# ---------------------------------------------------------------------------

def _setup_logging(verbose: bool = False) -> None:  
    """Configure root logger.

    If *rich* is installed, use its pretty handler; otherwise fallback to the
    stdlib handler.
    """

    level = logging.DEBUG if verbose else logging.INFO

    try:
        from rich.logging import RichHandler  

        logging.basicConfig(
            level=level,
            format="%(message)s",
            datefmt="[%X]",
            handlers=[RichHandler(rich_tracebacks=True, show_time=False)],
        )
    except ImportError:
        logging.basicConfig(level=level, format="%(levelname)s: %(message)s")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pdf2text",
        description="Convert scanned PDF files to searchable text using free OSS",
    )
    p.add_argument("input", help="Input PDF file or folder")
    p.add_argument("-o", "--output", help="Output .txt file or folder")
    p.add_argument("-b", "--batch", action="store_true", help="Treat input as folder")
    p.add_argument("--lang", default="eng", help="Tesseract language(s) (e.g. 'eng+deu')")
    p.add_argument("--tesseract-path", help="Path to tesseract executable")
    p.add_argument("--dpi", type=int, default=200, help="Image DPI (default: 200)")
    p.add_argument("-v", "--verbose", action="store_true", help="Verbose / debug logging")
    p.add_argument("--enhance", action="store_true", help="Enhance images before OCR")
    p.add_argument(
        "--chunk-size", type=int, default=1, metavar="N",
        help="Process N pages at once (faster, more memory; default: 1)",
    )
    p.add_argument("--parallel", action="store_true", help="Convert several PDFs at once (with -b)")
    p.add_argument("--max-workers", type=int, metavar="N", help="Limit workers for --parallel")
    p.add_argument("--version", action="version", version=f"pdf2text {__version__}")
    return p


def main(argv: list[str] | None = None) -> None:  
    """Program entry point (console-script)."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.parallel and not args.batch:
        parser.error("--parallel needs --batch")
    if args.max_workers is not None and not args.parallel:
        parser.error("--max-workers needs --parallel")

    _setup_logging(args.verbose)

    try:
        converter = PDFToTextConverter(tesseract_path=args.tesseract_path)

        if args.batch:
            in_path = Path(args.input).resolve()
            out_dir = (
                Path(args.output)
                if args.output
                else in_path.with_name(f"{in_path.name}_converted")
            )
            converted = converter.batch_convert(
                in_path,
                out_dir,
                dpi=args.dpi,
                enhance=args.enhance,
                lang=args.lang,
                parallel=args.parallel,
                max_workers=args.max_workers,
                chunk_size=args.chunk_size,
            )
            if converted:
                sys.exit(0)
            # 1 => every file failed, 2 => nothing to do
            sys.exit(1 if any(in_path.glob("*.pdf")) else 2)
        else:
            input_pdf = Path(args.input)
            output = Path(args.output) if args.output else input_pdf.with_suffix(".txt")
            if output.is_dir():
                output = output / f"{input_pdf.stem}.txt"
            converter.extract_text_from_pdf(
                input_pdf,
                output,
                dpi=args.dpi,
                enhance=args.enhance,
                lang=args.lang,
                chunk_size=args.chunk_size,
            )
    except Exception as exc:
        logging.error("Error: %s", exc)
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":  # pragma: no cover
    main(sys.argv[1:])
