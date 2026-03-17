#!/usr/bin/env python3
"""
Universal text extraction utility.

Supported formats:
  Plain text : .txt .md .py .js .ts .json .yaml .yml .html .css .xml .csv .tsv
               .c .cpp .h .hpp .java .go .rs .rb .php .swift .kt .scala .r .m
               .sql .graphql .gql .proto .toml .ini .cfg .conf .log .sh .bash .zsh
  PDF        : .pdf        (PyPDF2)
  Word       : .docx       (python-docx)
  PowerPoint : .pptx       (python-pptx)
  Excel      : .xlsx .xls  (openpyxl)
  EPUB       : .epub       (ebooklib + BeautifulSoup)
  Mobi/AZW3  : .mobi .azw3 (mobi — converted via calibre's ebook-convert or fallback)

Missing dependencies are auto-installed on first use.
"""

import os
import sys
import subprocess
from pathlib import Path
from typing import Optional


def _ensure_package(package: str, pip_name: str = None):
    """Import a package; if missing, install it automatically."""
    pip_name = pip_name or package
    try:
        __import__(package)
    except ImportError:
        print(f"  Installing {pip_name} ...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-q", pip_name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


# ── Plain text ─────────────────────────────────────────────────────
TEXT_EXTENSIONS = {
    '.txt', '.md', '.py', '.js', '.ts', '.json', '.yaml', '.yml',
    '.html', '.css', '.xml', '.sh', '.bash', '.zsh',
    '.c', '.cpp', '.h', '.hpp', '.java', '.go', '.rs',
    '.rb', '.php', '.swift', '.kt', '.scala', '.r', '.m',
    '.sql', '.graphql', '.gql', '.proto', '.toml', '.ini',
    '.cfg', '.conf', '.log', '.csv', '.tsv',
}


def _read_text(file_path: str) -> Optional[str]:
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return None


# ── PDF ────────────────────────────────────────────────────────────
def _read_pdf(file_path: str) -> Optional[str]:
    _ensure_package("PyPDF2")
    import PyPDF2

    try:
        text = ""
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text += f"\n--- Page {i + 1} ---\n{page_text}\n"
        return text
    except Exception as e:
        print(f"Error reading PDF {file_path}: {e}")
        return None


# ── DOCX ───────────────────────────────────────────────────────────
def _read_docx(file_path: str) -> Optional[str]:
    _ensure_package("docx", "python-docx")
    import docx

    try:
        doc = docx.Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs)
    except Exception as e:
        print(f"Error reading DOCX {file_path}: {e}")
        return None


# ── PPTX ───────────────────────────────────────────────────────────
def _read_pptx(file_path: str) -> Optional[str]:
    _ensure_package("pptx", "python-pptx")
    from pptx import Presentation

    try:
        prs = Presentation(file_path)
        texts = []
        for slide_num, slide in enumerate(prs.slides, 1):
            slide_texts = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        t = para.text.strip()
                        if t:
                            slide_texts.append(t)
                if shape.has_table:
                    for row in shape.table.rows:
                        row_text = " | ".join(
                            cell.text.strip() for cell in row.cells
                        )
                        if row_text.strip("| "):
                            slide_texts.append(row_text)
            if slide_texts:
                texts.append(f"\n--- Slide {slide_num} ---\n" + "\n".join(slide_texts))
        return "\n".join(texts)
    except Exception as e:
        print(f"Error reading PPTX {file_path}: {e}")
        return None


# ── XLSX / XLS ─────────────────────────────────────────────────────
def _read_xlsx(file_path: str) -> Optional[str]:
    _ensure_package("openpyxl")
    import openpyxl

    try:
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        texts = []
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            sheet_texts = [f"\n--- Sheet: {sheet_name} ---"]
            for row in ws.iter_rows(values_only=True):
                row_text = " | ".join(
                    str(cell) if cell is not None else "" for cell in row
                )
                if row_text.strip("| "):
                    sheet_texts.append(row_text)
            texts.append("\n".join(sheet_texts))
        wb.close()
        return "\n".join(texts)
    except Exception as e:
        print(f"Error reading XLSX {file_path}: {e}")
        return None


# ── EPUB ───────────────────────────────────────────────────────────
def _read_epub(file_path: str) -> Optional[str]:
    _ensure_package("ebooklib")
    _ensure_package("bs4", "beautifulsoup4")
    import ebooklib
    from ebooklib import epub
    from bs4 import BeautifulSoup

    try:
        book = epub.read_epub(file_path, options={"ignore_ncx": True})
        texts = []
        for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
            soup = BeautifulSoup(item.get_content(), "html.parser")
            text = soup.get_text(separator="\n", strip=True)
            if text:
                texts.append(text)
        return "\n\n".join(texts)
    except Exception as e:
        print(f"Error reading EPUB {file_path}: {e}")
        return None


# ── MOBI / AZW3 ───────────────────────────────────────────────────
def _read_mobi(file_path: str) -> Optional[str]:
    """
    Strategy:
      1. Try calibre's ebook-convert → EPUB → parse EPUB.
      2. Fallback: try mobi package (limited support).
    """
    import tempfile, shutil

    # Strategy 1: ebook-convert (calibre CLI)
    ebook_convert = shutil.which("ebook-convert")
    if ebook_convert:
        try:
            tmp_epub = tempfile.mktemp(suffix=".epub")
            subprocess.check_call(
                [ebook_convert, file_path, tmp_epub],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            text = _read_epub(tmp_epub)
            os.unlink(tmp_epub)
            return text
        except Exception as e:
            print(f"ebook-convert failed: {e}, trying fallback...")

    # Strategy 2: mobi package
    try:
        _ensure_package("mobi")
        import mobi

        tmp_dir = tempfile.mkdtemp()
        filepath, _ = mobi.extract(file_path)
        # mobi.extract returns path to extracted HTML
        if filepath and os.path.exists(filepath):
            _ensure_package("bs4", "beautifulsoup4")
            from bs4 import BeautifulSoup

            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                soup = BeautifulSoup(f.read(), "html.parser")
            text = soup.get_text(separator="\n", strip=True)
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return text
    except Exception as e:
        print(f"Error reading MOBI/AZW3 {file_path}: {e}")

    print(
        f"Cannot read {Path(file_path).suffix} file. "
        "Install Calibre (https://calibre-ebook.com) for best results."
    )
    return None


# ── Dispatcher ─────────────────────────────────────────────────────
READERS = {
    '.pdf':  _read_pdf,
    '.docx': _read_docx,
    '.pptx': _read_pptx,
    '.xlsx': _read_xlsx,
    '.xls':  _read_xlsx,
    '.epub': _read_epub,
    '.mobi': _read_mobi,
    '.azw3': _read_mobi,
}


def extract_text_from_file(file_path: str) -> Optional[str]:
    """
    Extract text from a file. Auto-detects format by extension.

    Supported: txt, md, json, yaml, csv, tsv, py, js, html, xml,
               pdf, docx, pptx, xlsx, xls, epub, mobi, azw3,
               and 30+ other plain-text extensions.

    Returns:
        Extracted text as string, or None on failure.
    """
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return None

    ext = Path(file_path).suffix.lower()

    if ext in TEXT_EXTENSIONS:
        return _read_text(file_path)

    reader = READERS.get(ext)
    if reader:
        return reader(file_path)

    # Unknown extension — try reading as plain text
    print(f"Unknown extension '{ext}', attempting plain-text read...")
    return _read_text(file_path)


def get_file_info(file_path: str) -> dict:
    """Return basic metadata about a file."""
    stat = os.stat(file_path)
    return {
        "path": file_path,
        "name": Path(file_path).name,
        "extension": Path(file_path).suffix.lower(),
        "size_bytes": stat.st_size,
        "size_human": _human_size(stat.st_size),
    }


def _human_size(nbytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} TB"


# ── CLI ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Extract text from files")
    parser.add_argument("files", nargs="+", help="Input file(s)")
    parser.add_argument("--info", action="store_true", help="Show file info only")
    args = parser.parse_args()

    for fp in args.files:
        if args.info:
            info = get_file_info(fp)
            print(f"{info['name']}  ({info['size_human']})  [{info['extension']}]")
            continue

        print(f"\n{'=' * 60}")
        print(f"File: {fp}")
        print('=' * 60)

        text = extract_text_from_file(fp)
        if text:
            print(f"Extracted {len(text):,} characters")
            print(f"\n{text[:500]}")
            if len(text) > 500:
                print(f"\n... ({len(text) - 500:,} more characters)")
        else:
            print("Failed to extract text.")
