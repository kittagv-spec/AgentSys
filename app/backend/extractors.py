"""Text extraction and structure-aware chunking for Phase 4.

Each extractor turns one document into plain text plus a list of
``(heading_path, text)`` blocks. Heading paths let the chunker keep section
boundaries so retrieval can cite "Section > Subsection". Only locally-supported
formats are handled here; unsupported extensions are reported, not guessed.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from pathlib import Path

#: Approximate characters per token (Architecture §9); chunker targets this.
CHARS_PER_TOKEN = 4
#: Target chunk size in tokens.
CHUNK_TOKENS = 400
#: Overlap between adjacent chunks in tokens.
CHUNK_OVERLAP_TOKENS = 60
#: Chunker version stamped into the manifest (ADR-005).
CHUNKER_VERSION = "phase4-chunker-v1"


class ExtractError(Exception):
    """User-presentable extraction failure."""


@dataclass
class Block:
    heading_path: str
    text: str


@dataclass
class Extracted:
    title: str
    doc_kind: str
    extractor: str
    blocks: list[Block] = field(default_factory=list)

    @property
    def full_text(self) -> str:
        return "\n".join(b.text for b in self.blocks)


# -- per-format extractors ----------------------------------------------------

def _extract_txt(path: Path) -> Extracted:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise ExtractError(f"cannot read {path}: {exc}") from exc
    return Extracted(title=path.stem, doc_kind="text",
                     extractor="plain", blocks=[Block("", text)])


def _split_markdown_headings(text: str) -> list[Block]:
    """Split markdown on ATX headings, preserving the heading path."""
    blocks: list[Block] = []
    stack: list[tuple[int, str]] = []
    current_lines: list[str] = []
    current_path = ""

    def flush():
        if current_lines and "".join(current_lines).strip():
            blocks.append(Block(current_path, "\n".join(current_lines).strip()))
        current_lines.clear()

    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            hashes = len(line) - len(line.lstrip("#"))
            title = line.lstrip("#").strip()
            if hashes >= 1 and hashes <= 6 and title:
                flush()
                stack = [(lvl, t) for (lvl, t) in stack if lvl < hashes]
                stack.append((hashes, title))
                current_path = " > ".join(t for _, t in stack)
                continue
        current_lines.append(line)
    flush()
    return blocks


def _extract_md(path: Path) -> Extracted:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise ExtractError(f"cannot read {path}: {exc}") from exc
    blocks = _split_markdown_headings(text) or [Block("", text.strip())]
    return Extracted(title=path.stem, doc_kind="markdown",
                     extractor="markdown", blocks=blocks)


def _extract_csv(path: Path) -> Extracted:
    try:
        raw = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        raise ExtractError(f"cannot read {path}: {exc}") from exc

    delimiter = "\t" if path.suffix.lower() == ".tsv" else ","

    try:
        reader = csv.reader(io.StringIO(raw), delimiter=delimiter)
        rows = list(reader)
    except csv.Error as exc:
        raise ExtractError(f"malformed CSV/TSV {path}: {exc}") from exc

    if not rows:
        return Extracted(
            title=path.stem,
            doc_kind="csv",
            extractor="csv",
            blocks=[],
        )

    output = io.StringIO(newline="")
    writer = csv.writer(
        output,
        delimiter=delimiter,
        lineterminator="\n",
    )
    writer.writerows(rows)

    return Extracted(
        title=path.stem,
        doc_kind="csv",
        extractor="csv",
        blocks=[Block("", output.getvalue().rstrip("\n"))],
    )


def _extract_xlsx(path: Path) -> Extracted:
    try:
        from openpyxl import load_workbook  # type: ignore
    except ImportError as exc:
        raise ExtractError("openpyxl is not installed") from exc
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
        blocks = []
        for sheet in workbook.worksheets:
            rows = []
            for row in sheet.iter_rows(values_only=True):
                values = [str(value).strip() for value in row if value is not None and str(value).strip()]
                if values:
                    rows.append(" | ".join(values))
            if rows:
                blocks.append(Block(sheet.title, "\n".join(rows)))
        workbook.close()
    except Exception as exc:  # noqa: BLE001
        raise ExtractError(f"cannot read XLSX {path}: {exc}") from exc
    return Extracted(title=path.stem, doc_kind="spreadsheet", extractor="openpyxl", blocks=blocks)

def _extract_pdf(path: Path) -> Extracted:
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError as exc:
        raise ExtractError("pypdf is not installed") from exc
    try:
        reader = PdfReader(str(path))
    except Exception as exc:  # noqa: BLE001 - library raises broad errors
        raise ExtractError(f"cannot open PDF {path}: {exc}") from exc
    if reader.is_encrypted:
        try:
            if not reader.decrypt(""):
                raise ExtractError("PDF is encrypted and requires a password")
        except ExtractError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise ExtractError(f"cannot decrypt PDF (empty password attempt failed): {exc}") from exc
    blocks: list[Block] = []
    for i, page in enumerate(reader.pages):
        try:
            page_text = page.extract_text() or ""
        except Exception:  # noqa: BLE001
            page_text = ""
        page_text = page_text.strip()
        if page_text:
            blocks.append(Block(f"Page {i + 1}", page_text))
    title = path.stem
    try:
        meta_title = (reader.metadata or {}).get("/Title")
        if meta_title:
            title = str(meta_title).strip() or title
    except Exception:  # noqa: BLE001
        pass
    return Extracted(title=title, doc_kind="pdf", extractor="pypdf",
                     blocks=blocks)


def _extract_docx(path: Path) -> Extracted:
    try:
        import docx  # type: ignore
    except ImportError as exc:
        raise ExtractError("python-docx is not installed") from exc
    try:
        doc = docx.Document(str(path))
    except Exception as exc:  # noqa: BLE001
        raise ExtractError(f"cannot open DOCX {path}: {exc}") from exc
    stack: list[tuple[int, str]] = []
    current_path = ""
    blocks: list[Block] = []
    current: list[str] = []

    def flush():
        if current and "".join(current).strip():
            blocks.append(Block(current_path, "\n".join(current).strip()))
        current.clear()

    for para in doc.paragraphs:
        style = (para.style.name if para.style else "") or ""
        text = para.text.strip()
        if not text:
            continue
        if style.lower().startswith("heading"):
            try:
                level = int(style.lower().replace("heading", "").strip() or "1")
            except ValueError:
                level = 1
            flush()
            stack = [(lvl, t) for (lvl, t) in stack if lvl < level]
            stack.append((level, text))
            current_path = " > ".join(t for _, t in stack)
            continue
        current.append(text)
    flush()
    return Extracted(title=path.stem, doc_kind="docx",
                     extractor="python-docx", blocks=blocks)


_EXTRACTORS = {
    ".txt": _extract_txt, ".log": _extract_txt, ".json": _extract_txt,
    ".md": _extract_md, ".markdown": _extract_md, ".html": _extract_txt,
    ".htm": _extract_txt,
    ".csv": _extract_csv, ".tsv": _extract_csv,
    ".pdf": _extract_pdf,
    ".docx": _extract_docx,
    ".xlsx": _extract_xlsx,
}


def extract(path: str | Path) -> Extracted:
    """Extract a document by extension. Raises :class:`ExtractError`."""
    path = Path(path)
    ext = path.suffix.lower()
    fn = _EXTRACTORS.get(ext)
    if fn is None:
        raise ExtractError(f"Unsupported document type: {ext or '(none)'}")
    return fn(path)


# -- structure-aware chunker --------------------------------------------------

def _token_estimate(text: str) -> int:
    return max(1, len(text) // CHARS_PER_TOKEN)


def chunk(extracted: Extracted, *, chunk_tokens: int = CHUNK_TOKENS,
          overlap_tokens: int = CHUNK_OVERLAP_TOKENS) -> list[dict]:
    """Split extracted blocks into overlapping, section-aware chunks."""
    if chunk_tokens <= 0:
        raise ValueError("chunk_tokens must be greater than zero")
    if overlap_tokens < 0 or overlap_tokens >= chunk_tokens:
        raise ValueError(
            "overlap_tokens must be >= 0 and less than chunk_tokens"
        )

    target_chars = chunk_tokens * CHARS_PER_TOKEN
    overlap_chars = overlap_tokens * CHARS_PER_TOKEN
    out: list[dict] = []
    index = 0

    for block in extracted.blocks:
        text = block.text.strip()
        if not text:
            continue

        heading = block.heading_path
        start = 0

        while start < len(text):
            piece = text[start:]

            if len(piece) <= target_chars:
                chunk_text = piece.strip()
                if chunk_text:
                    out.append({
                        "chunk_index": index,
                        "heading_path": heading,
                        "text": chunk_text,
                        "token_count": _token_estimate(chunk_text),
                    })
                    index += 1
                break

            cut = piece.rfind(" ", 0, target_chars)
            if cut <= 0:
                cut = target_chars

            chunk_text = piece[:cut].strip()
            if chunk_text:
                out.append({
                    "chunk_index": index,
                    "heading_path": heading,
                    "text": chunk_text,
                    "token_count": _token_estimate(chunk_text),
                })
                index += 1

            # Advance in the original text while retaining overlap.
            start += max(1, cut - overlap_chars)

    return out
