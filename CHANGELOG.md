# Changelog

All notable changes to this project will be documented in this file.

## [0.1.2] - 2026-12-31
### Fixed
- The installed `pdf2text` command converted the file but then ended with `NameError: name 'sys' is not defined`.
- `--chunk-size`, `--parallel` and `--max-workers` were described in the README but missing from the command.
- Parallel batch conversion failed because its worker could not be sent to other processes.
- One damaged PDF no longer stops a whole batch, and a batch in which every file failed exits with 1.
- `pdf2text folder/ -b` wrote its results inside the folder instead of next to it.
- `-o` accepts an existing folder, and creates missing ones.
- The Python functions accept plain text paths, as the README examples show.

## [0.1.1] - 2025-07-18
### Added
- First public release on PyPI under the name **pdf2text-ocr** (PyPI namespace `pdf2text` was taken).
- Multi-language OCR, chunked processing, parallel batch mode, `pdf2text` CLI, Docker image (Docker repo renamed to `pdf2text-ocr`).

## Unreleased
### Added
- Streaming generator `PDFToTextConverter.iter_pages()` to process PDFs page-by-page.
- Asynchronous helper `PDFToTextConverter.extract_text_async()` which off-loads page OCR to a process or thread pool for multi-core utilisation.
- Internal helpers `_render_page`, `_ocr_page`, `_write_output` for cleaner codebase.
- Comprehensive unit-test suite covering utils, converter edge-cases, streaming and async paths, batch conversion, and CLI help.
- `log_level` parameter in `PDFToTextConverter.__init__` for programmatic control of verbosity.
- CLI flags `--lang` (multi-language OCR) and `--version`; converter APIs accept `lang`.
- Exit codes: 0 success, 2 no files converted, ≥1 unexpected error.
- Pre-commit configuration and Makefile targets for lint, test, build.

### Changed
- `batch_convert` now logs full stack traces in debug mode and only catches specific expected errors, preventing silent failure of unrelated bugs.

### Performance
- new `tesseract_config` (reuse engine), `chunk_size` for multi-page rendering/OCR, and parallel `batch_convert`.
