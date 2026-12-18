from io import BytesIO
from pathlib import PurePath

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from blossom.modules.policies.contract import DocumentType
from blossom.modules.policies.errors import DocumentRejected, DocumentUnreadable

MAX_DOCUMENT_BYTES = 2 * 1024 * 1024
MAX_TITLE_CHARS = 200
TYPE_BY_SUFFIX = {".md": DocumentType.MARKDOWN, ".txt": DocumentType.TEXT, ".pdf": DocumentType.PDF}


def document_type(filename: str) -> DocumentType:
    file_type = TYPE_BY_SUFFIX.get(PurePath(filename).suffix.lower())
    if file_type is None:
        raise DocumentRejected("document_type_not_supported")
    return file_type


def check_size(content: bytes) -> None:
    if not content:
        raise DocumentRejected("document_empty")
    if len(content) > MAX_DOCUMENT_BYTES:
        raise DocumentRejected("document_too_large")


def document_title(filename: str) -> str:
    stem = PurePath(filename).stem.replace("-", " ").replace("_", " ").strip()
    return (stem or "Untitled document").capitalize()[:MAX_TITLE_CHARS]


def extract_text(content: bytes, file_type: DocumentType) -> str:
    if file_type is DocumentType.PDF:
        return _pdf_text(content)
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DocumentUnreadable("document_not_utf8") from exc


def _pdf_text(content: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
    except PdfReadError as exc:
        raise DocumentUnreadable("pdf_not_readable") from exc
    text = "\n\n".join(page.strip() for page in pages if page.strip())
    if not text:
        raise DocumentUnreadable("pdf_has_no_text")
    return text
