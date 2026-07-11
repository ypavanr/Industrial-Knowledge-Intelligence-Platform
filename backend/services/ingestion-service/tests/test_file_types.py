from app.services.file_types import is_denylisted, is_parseable, is_zip, sanitize_relative_path, sniff_mime_type

PDF_MAGIC = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<< /Type /Catalog >>\nendobj\n"
ZIP_MAGIC = b"PK\x03\x04" + b"\x00" * 26
# Minimal but structurally valid PNG: signature + IHDR chunk (1x1, 8-bit RGB).
PNG_MAGIC = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\x0dIHDR"
    b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
)


def test_sniff_pdf_by_content_not_extension():
    assert sniff_mime_type(PDF_MAGIC, "report.txt") == "application/pdf"


def test_sniff_png():
    assert sniff_mime_type(PNG_MAGIC, "photo.jpg") == "image/png"


def test_dxf_extension_override_for_text_content():
    dxf_text = b"0\nSECTION\n2\nHEADER\n0\nENDSEC\n0\nEOF\n"
    assert sniff_mime_type(dxf_text, "drawing.dxf") == "image/vnd.dxf"


def test_csv_extension_override():
    csv_text = b"equipment,failure\nRM-05,bearing wear\n"
    assert sniff_mime_type(csv_text, "log.csv") == "text/csv"


def test_is_zip_detects_by_magic_and_extension():
    assert is_zip("application/zip", "archive.bin")
    assert is_zip("application/octet-stream", "archive.zip")
    assert not is_zip("application/pdf", "report.pdf")


def test_denylist_blocks_executables():
    assert is_denylisted("application/x-dosexec", "payload.exe")
    assert is_denylisted("application/pdf", "script.sh")
    assert not is_denylisted("application/pdf", "manual.pdf")


def test_parseable_formats():
    assert is_parseable("application/pdf", "manual.pdf")
    assert is_parseable("image/vnd.dxf", "drawing.dxf")
    assert not is_parseable("application/acad", "part.dwg")


def test_sanitize_relative_path_blocks_traversal():
    # ".." components are dropped outright (not resolved) — the resulting
    # path can never climb above the document_id/ prefix it gets joined to,
    # which is the actual security property, even though it doesn't match
    # shell-style path resolution semantics.
    assert sanitize_relative_path("../../etc/passwd") == "etc/passwd"
    assert sanitize_relative_path("folder/../../secret.txt") == "folder/secret.txt"
    assert ".." not in sanitize_relative_path("folder/../../secret.txt").split("/")
    assert sanitize_relative_path("normal/sub/file.pdf") == "normal/sub/file.pdf"
