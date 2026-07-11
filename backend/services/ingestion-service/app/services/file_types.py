"""Content-sniffing based file classification.

We trust `python-magic` (libmagic) over file extensions/claimed content-type
headers — an uploaded file claiming to be a PDF gets verified as actually
being one. Extensions are only used as a tie-breaker for text-based formats
libmagic can't distinguish on its own (e.g. DXF, which is plain ASCII).
"""
import os

import magic

# Formats the Parser Worker (Step 2) knows how to structurally parse.
# Everything else is stored as-is with parseable=False (e.g. DWG, which has
# no reliable open-source parser).
PARSEABLE_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "text/csv",
    "image/png",
    "image/jpeg",
    "image/tiff",
    "text/html",
    "message/rfc822",
    "image/vnd.dxf",
}

PARSEABLE_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".csv", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".html", ".htm", ".eml", ".dxf"}

ZIP_MIME_TYPES = {"application/zip", "application/x-zip-compressed"}

# Denylist: defense against arbitrary/malicious uploads (executables and
# scripts), not a restriction to only the formats we structurally parse —
# unsupported document-like formats (e.g. DWG) still pass through to storage.
DENYLISTED_MIME_TYPES = {
    "application/x-executable",
    "application/x-dosexec",
    "application/x-mach-binary",
    "application/x-elf",
    "application/x-sharedlib",
    "application/vnd.microsoft.portable-executable",
    "application/x-msdownload",
    "application/x-msdos-program",
}
DENYLISTED_EXTENSIONS = {".exe", ".dll", ".so", ".bat", ".cmd", ".sh", ".ps1", ".com", ".scr", ".msi"}

_EXTENSION_MIME_OVERRIDES = {
    ".dxf": "image/vnd.dxf",
    ".csv": "text/csv",
    ".eml": "message/rfc822",
}


def sniff_mime_type(data: bytes, filename: str) -> str:
    """Detect the real MIME type by sniffing file content, with a narrow
    extension-based override for text-like formats libmagic can't tell apart
    (DXF/CSV/EML all sniff as text/plain or similar)."""
    detected = magic.from_buffer(data, mime=True)
    ext = os.path.splitext(filename)[1].lower()

    if detected in ("text/plain", "text/x-c", "application/octet-stream") and ext in _EXTENSION_MIME_OVERRIDES:
        return _EXTENSION_MIME_OVERRIDES[ext]

    return detected


def is_zip(mime_type: str, filename: str) -> bool:
    return mime_type in ZIP_MIME_TYPES or filename.lower().endswith(".zip")


def is_denylisted(mime_type: str, filename: str) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    return mime_type in DENYLISTED_MIME_TYPES or ext in DENYLISTED_EXTENSIONS


def is_parseable(mime_type: str, filename: str) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    return mime_type in PARSEABLE_MIME_TYPES or ext in PARSEABLE_EXTENSIONS


def sanitize_relative_path(filename: str) -> str:
    """Strip path-traversal components (zip-slip) from a filename/zip member
    path while preserving legitimate subdirectory structure."""
    parts = [p for p in filename.replace("\\", "/").split("/") if p not in ("", ".", "..")]
    return "/".join(parts) or "unnamed_file"
