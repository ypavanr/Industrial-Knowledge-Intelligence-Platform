"""Unit tests for each format parser using small synthetic files generated
in-process (no external fixtures needed)."""
import io
import uuid

DOC_ID = uuid.uuid4()


def test_parse_docx_extracts_text_headings_and_table():
    import docx

    from app.services.parsers.docx_parser import parse_docx

    document = docx.Document()
    document.add_heading("Bearing Failure Report", level=1)
    document.add_paragraph("The compressor bearing failed after 4000 hours.")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Part"
    table.cell(0, 1).text = "Qty"
    table.cell(1, 0).text = "SKF6205"
    table.cell(1, 1).text = "2"

    buf = io.BytesIO()
    document.save(buf)

    parsed = parse_docx(DOC_ID, "report.docx", buf.getvalue())

    assert "compressor bearing failed" in parsed.text
    assert parsed.hierarchy[0].text == "Bearing Failure Report"
    assert parsed.hierarchy[0].level == 1
    assert parsed.tables[0].rows == [["Part", "Qty"], ["SKF6205", "2"]]
    assert parsed.requires_ocr is False
    assert parsed.parser == "python-docx"


def test_parse_xlsx_extracts_sheet_as_table():
    import openpyxl

    from app.services.parsers.xlsx_parser import parse_xlsx

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Inventory"
    ws.append(["Equipment", "Failure"])
    ws.append(["RM-05", "Bearing wear"])

    buf = io.BytesIO()
    wb.save(buf)

    parsed = parse_xlsx(DOC_ID, "inventory.xlsx", buf.getvalue())

    assert parsed.pages == 1
    assert parsed.tables[0].rows == [["Equipment", "Failure"], ["RM-05", "Bearing wear"]]
    assert "RM-05" in parsed.text
    assert parsed.requires_ocr is False


def test_parse_csv_extracts_rows():
    from app.services.parsers.csv_parser import parse_csv

    data = b"equipment,failure_type\nRM-05,bearing wear\nC-204,vibration\n"
    parsed = parse_csv(DOC_ID, "log.csv", data)

    assert parsed.tables[0].rows[0] == ["equipment", "failure_type"]
    assert ["RM-05", "bearing wear"] in parsed.tables[0].rows
    assert parsed.requires_ocr is False


def test_parse_html_extracts_headings_table_and_images():
    from app.services.parsers.html_parser import parse_html

    html = b"""
    <html><body>
    <h1>Vibration Analysis</h1>
    <p>Compressor C-204 tripped on high vibration.</p>
    <table><tr><th>Sensor</th><th>Reading</th></tr><tr><td>VIB-1</td><td>9.2mm/s</td></tr></table>
    <img src="chart.png" />
    </body></html>
    """
    parsed = parse_html(DOC_ID, "report.html", html)

    assert parsed.hierarchy[0].text == "Vibration Analysis"
    assert parsed.tables[0].rows == [["Sensor", "Reading"], ["VIB-1", "9.2mm/s"]]
    assert len(parsed.images) == 1
    assert "tripped on high vibration" in parsed.text


def test_parse_eml_extracts_headers_and_body():
    from email.message import EmailMessage

    from app.services.parsers.eml_parser import parse_eml

    msg = EmailMessage()
    msg["Subject"] = "Pump P-12 Inspection Due"
    msg["From"] = "tech@plant.example"
    msg["To"] = "maintenance@plant.example"
    msg.set_content("Please schedule inspection for Pump P-12 by Friday.")

    parsed = parse_eml(DOC_ID, "notice.eml", bytes(msg))

    assert "Pump P-12 Inspection Due" in parsed.text
    assert "schedule inspection" in parsed.text
    assert parsed.hierarchy[0].text == "Pump P-12 Inspection Due"


def test_parse_dxf_extracts_text_entities_and_layer_summary():
    import ezdxf

    from app.services.parsers.dxf_parser import parse_dxf

    doc = ezdxf.new()
    doc.layers.add("EQUIPMENT")
    msp = doc.modelspace()
    msp.add_text("PUMP P-12", dxfattribs={"layer": "EQUIPMENT"})
    msp.add_line((0, 0), (10, 10))

    buf = io.StringIO()
    doc.write(buf)
    data = buf.getvalue().encode("utf-8")

    parsed = parse_dxf(DOC_ID, "drawing.dxf", data)

    assert "PUMP P-12" in parsed.text
    assert parsed.requires_ocr is False
    assert any("LINE" in row[0] for row in parsed.tables[0].rows if row[0] != "Entity Type")


def test_parse_pdf_text_based_extracts_text_and_no_ocr_flag():
    import fitz

    from app.services.parsers.pdf_parser import parse_pdf

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Motor RM-05 vibration exceeded threshold at 14:32.")
    data = doc.tobytes()
    doc.close()

    parsed = parse_pdf(DOC_ID, "alert.pdf", data)

    assert "Motor RM-05" in parsed.text
    assert parsed.requires_ocr is False
    assert parsed.pages == 1


def test_parse_pdf_blank_page_flags_requires_ocr():
    import fitz

    from app.services.parsers.pdf_parser import parse_pdf

    doc = fitz.open()
    doc.new_page()  # no text at all -> looks scanned
    data = doc.tobytes()
    doc.close()

    parsed = parse_pdf(DOC_ID, "scanned.pdf", data)

    assert parsed.requires_ocr is True
