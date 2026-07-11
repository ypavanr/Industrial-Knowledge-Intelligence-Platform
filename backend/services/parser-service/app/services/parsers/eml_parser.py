import uuid
from email import message_from_bytes
from email.message import Message

from bs4 import BeautifulSoup

from shared.schemas import ParsedDocument, ParsedHeading


def _extract_body(msg: Message) -> str:
    if msg.is_multipart():
        # Prefer text/plain; fall back to stripped text/html.
        plain_parts, html_parts = [], []
        for part in msg.walk():
            if part.get_content_disposition() == "attachment":
                continue
            content_type = part.get_content_type()
            try:
                payload = part.get_payload(decode=True)
            except Exception:
                continue
            if payload is None:
                continue
            charset = part.get_content_charset() or "utf-8"
            decoded = payload.decode(charset, errors="replace")
            if content_type == "text/plain":
                plain_parts.append(decoded)
            elif content_type == "text/html":
                html_parts.append(decoded)
        if plain_parts:
            return "\n".join(plain_parts)
        if html_parts:
            return "\n".join(BeautifulSoup(html, "html.parser").get_text(separator="\n", strip=True) for html in html_parts)
        return ""

    payload = msg.get_payload(decode=True)
    if payload is None:
        return msg.get_payload() or ""
    charset = msg.get_content_charset() or "utf-8"
    decoded = payload.decode(charset, errors="replace")
    if msg.get_content_type() == "text/html":
        return BeautifulSoup(decoded, "html.parser").get_text(separator="\n", strip=True)
    return decoded


def parse_eml(document_id: uuid.UUID, filename: str, data: bytes) -> ParsedDocument:
    msg = message_from_bytes(data)

    headers = {
        "Subject": msg.get("Subject", ""),
        "From": msg.get("From", ""),
        "To": msg.get("To", ""),
        "Date": msg.get("Date", ""),
    }
    header_text = "\n".join(f"{k}: {v}" for k, v in headers.items() if v)
    body = _extract_body(msg)

    attachments = [
        part.get_filename()
        for part in (msg.walk() if msg.is_multipart() else [])
        if part.get_content_disposition() == "attachment" and part.get_filename()
    ]
    hierarchy = [ParsedHeading(level=1, text=headers["Subject"])] if headers["Subject"] else []
    if attachments:
        hierarchy.append(ParsedHeading(level=2, text=f"Attachments: {', '.join(attachments)}"))

    return ParsedDocument(
        document_id=document_id,
        filename=filename,
        text=f"{header_text}\n\n{body}".strip(),
        tables=[],
        images=[],
        pages=1,
        requires_ocr=False,
        hierarchy=hierarchy,
        parser="email",
    )
