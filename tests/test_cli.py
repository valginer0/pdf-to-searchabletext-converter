"""Lightweight CLI smoke tests using subprocess and monkeypatched internals."""
import sys
import subprocess
from pathlib import Path
import pytest


@pytest.fixture
def dummy_pdf(tmp_path: Path) -> Path:
    pdf = tmp_path / "dummy.pdf"
    pdf.write_bytes(b"%PDF-1.4\n%EOF")
    return pdf


@pytest.mark.skipif(sys.platform.startswith("win"), reason="WSL path hackery on Windows shells")
def test_cli_help_runs(monkeypatch):
    """`pdf2text --help` should exit 0 and print usage with mocks injected."""
    # Patch internals so CLI doesn't touch binaries when parser instantiates converter
    monkeypatch.setattr(
        "pdf2text.converter.pytesseract.get_tesseract_version", lambda: "5.0"
    )
    monkeypatch.setattr(
        "pdf2text.converter.convert_from_path", lambda *a, **kw: []
    )

    res = subprocess.run(
        [sys.executable, "-m", "pdf2text.cli", "--help"], capture_output=True, text=True
    )
    assert res.returncode == 0
    assert "Convert scanned PDF files" in res.stdout

    # version flag
    ver = subprocess.run(
        [sys.executable, "-m", "pdf2text.cli", "--version"], capture_output=True, text=True
    )
    assert ver.stdout.startswith("pdf2text ")


def _make_pdf(path: Path) -> None:
    from PIL import Image

    Image.new("RGB", (300, 200), "white").save(path, "PDF")


def _run_entry_point(*args: str) -> subprocess.CompletedProcess:
    """Call main() the way the installed command does (not through ``-m``)."""
    code = "from pdf2text.cli import main; main()"
    return subprocess.run([sys.executable, "-c", code, *args], capture_output=True, text=True)


def test_entry_point_single_file(tmp_path):
    pdf, out = tmp_path / "a.pdf", tmp_path / "a.txt"
    _make_pdf(pdf)
    res = _run_entry_point(str(pdf), "-o", str(out), "--chunk-size", "2")
    assert res.returncode == 0, res.stderr
    assert "Page 1" in out.read_text(encoding="utf-8")


def test_entry_point_missing_file(tmp_path):
    res = _run_entry_point(str(tmp_path / "none.pdf"))
    assert res.returncode == 1
    assert "NameError" not in res.stderr


@pytest.mark.parametrize("extra", [[], ["--parallel", "--max-workers", "2"]])
def test_entry_point_batch_skips_damaged_file(tmp_path, extra):
    src, out = tmp_path / "in", tmp_path / "out"
    src.mkdir()
    _make_pdf(src / "a.pdf")
    (src / "b.pdf").write_text("not a pdf")
    _make_pdf(src / "c.pdf")
    res = _run_entry_point(str(src), "-b", "-o", str(out), *extra)
    assert res.returncode == 0, res.stderr
    assert sorted(p.name for p in out.iterdir()) == ["a.txt", "c.txt"]


def test_entry_point_batch_default_output_and_all_failed(tmp_path):
    src = tmp_path / "in"
    src.mkdir()
    assert _run_entry_point(f"{src}/", "-b").returncode == 2  # nothing to do
    (src / "bad.pdf").write_text("not a pdf")
    assert _run_entry_point(f"{src}/", "-b").returncode == 1
    _make_pdf(src / "a.pdf")
    assert _run_entry_point(f"{src}/", "-b").returncode == 0
    assert (tmp_path / "in_converted" / "a.txt").exists()  # next to the folder, not inside


def test_entry_point_output_folder_and_wrong_options(tmp_path):
    pdf = tmp_path / "a.pdf"
    _make_pdf(pdf)
    out = tmp_path / "out"
    out.mkdir()
    assert _run_entry_point(str(pdf), "-o", str(out)).returncode == 0
    assert (out / "a.txt").exists()
    assert _run_entry_point(str(pdf), "-o", str(tmp_path / "new" / "b.txt")).returncode == 0
    assert _run_entry_point(str(pdf), "-b").returncode == 1  # a file is not a folder
    assert _run_entry_point(str(pdf), "--parallel").returncode == 2
    missing = _run_entry_point(str(pdf), "--tesseract-path", "/no/such/tesseract")
    assert missing.returncode == 1
    assert "Traceback" not in missing.stderr
