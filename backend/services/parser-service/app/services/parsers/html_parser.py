import uuid

from bs4 import BeautifulSoup

from shared.schemas import ParsedDocument, ParsedHeading, ParsedImage, ParsedTable

_HEADING_TAGS = {f"h{i}": i for i in range(1, 7)}


def parse_html(document_id: uuid.UUID, filename: str, data: bytes) -> ParsedDocument:
    soup = BeautifulSoup(data, "html.parser")

    hierarchy = [
        ParsedHeading(level=_HEADING_TAGS[tag.name], text=tag.get_text(strip=True))
        for tag in soup.find_all(list(_HEADING_TAGS.keys()))
        if tag.get_text(strip=True)
    ]

    tables: list[ParsedTable] = []
    for tbl_index, table in enumerate(soup.find_all("table")):
        rows = [[cell.get_text(strip=True) for cell in row.find_all(["td", "th"])] for row in table.find_all("tr")]
        tables.append(ParsedTable(index=tbl_index, rows=rows))

    images = [ParsedImage(index=i) for i, _ in enumerate(soup.find_all("img"))]

    text = soup.get_text(separator="\n", strip=True)

    return ParsedDocument(
        document_id=document_id,
        filename=filename,
        text=text,
        tables=tables,
        images=images,
        pages=1,
        requires_ocr=False,
        hierarchy=hierarchy,
        parser="beautifulsoup4",
    )
