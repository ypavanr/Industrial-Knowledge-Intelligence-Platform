import os
import sys
import time
import asyncio
import tempfile
import subprocess
import logging

# ==========================================
# CONFIGURATION
# ==========================================
# REPLACE THIS WITH YOUR ACTUAL NGROK TOKEN
# Get it from: https://dashboard.ngrok.com/get-started/your-authtoken
NGROK_AUTH_TOKEN = "YOUR_NGROK_AUTH_TOKEN_HERE"
# ==========================================


def _run(cmd, check=True):
    print(f"$ {' '.join(cmd)}")
    return subprocess.run(cmd, check=check)


def setup_environment():
    print("Installing system dependencies...")
    # Several vision libs docling pulls in (opencv, easyocr) need libGL/glib
    # at import time even though we never open a window. Ignore failures -
    # apt hiccups (mirror flakiness) shouldn't be fatal for packages we may
    # already have.
    subprocess.run(
        "apt-get update -qq && apt-get install -y -qq libgl1 libglib2.0-0",
        shell=True,
    )

    print("Installing Python packages (docling, FastAPI, etc. - first run can take a few minutes)...")
    # Unlike paddlepaddle-gpu, PyPI's torch wheels bundle a working CUDA
    # runtime themselves, so a plain install here is enough to get the T4
    # GPU working - no CUDA-version index juggling needed.
    _run([
        sys.executable, "-m", "pip", "install", "-q",
        "docling", "easyocr", "fastapi", "uvicorn", "python-multipart",
        "pyngrok", "nest-asyncio", "Pillow",
    ])

    print("Environment setup complete!")


# 1. Run the setup BEFORE importing the installed packages
setup_environment()

import torch
import nest_asyncio
import uvicorn
from PIL import Image
from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from pyngrok import ngrok

from docling.document_converter import DocumentConverter, PdfFormatOption
try:
    from docling.document_converter import ImageFormatOption
except ImportError:
    # Some docling releases reuse PdfFormatOption for images too.
    ImageFormatOption = PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import (
    PdfPipelineOptions,
    EasyOcrOptions,
    AcceleratorOptions,
    AcceleratorDevice,
    TableFormerMode,
)

# Disable noisy library loggers
logging.getLogger("docling").setLevel(logging.ERROR)
logging.getLogger("easyocr").setLevel(logging.ERROR)

# Initialize FastAPI
app = FastAPI(title="Docling Text Extraction API")

# Request logging - every request gets one line with a timestamp, and
# /extract additionally logs the filename it received and what it produced.
# Written to both stdout (visible in the Colab cell output) and a log file
# so it survives after the cell output scrolls away.
LOG_FILE = "/content/api_requests.log" if os.path.isdir("/content") else "api_requests.log"

request_logger = logging.getLogger("api_requests")
request_logger.setLevel(logging.INFO)
request_logger.propagate = False
_log_formatter = logging.Formatter("%(asctime)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

_stream_handler = logging.StreamHandler()
_stream_handler.setFormatter(_log_formatter)
request_logger.addHandler(_stream_handler)

try:
    _file_handler = logging.FileHandler(LOG_FILE)
    _file_handler.setFormatter(_log_formatter)
    request_logger.addHandler(_file_handler)
    print(f"Logging API requests to stdout and {LOG_FILE}")
except OSError as e:
    print(f"Could not open log file {LOG_FILE} ({e}) - logging to stdout only.")


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.monotonic()
    client_ip = request.client.host if request.client else "unknown"
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = (time.monotonic() - start) * 1000
        request_logger.info(
            f"{client_ip} {request.method} {request.url.path} -> ERROR ({duration_ms:.1f}ms)"
        )
        raise
    duration_ms = (time.monotonic() - start) * 1000
    request_logger.info(
        f"{client_ip} {request.method} {request.url.path} -> {response.status_code} ({duration_ms:.1f}ms)"
    )
    return response

GPU_AVAILABLE = torch.cuda.is_available()
if GPU_AVAILABLE:
    print(f"GPU detected: {torch.cuda.get_device_name(0)} - Docling will run on CUDA.")
else:
    print(
        "No GPU detected (torch.cuda.is_available() is False) - Docling will run on CPU.\n"
        "If you expected the T4 GPU, check Runtime > Change runtime type > T4 GPU in Colab."
    )

SUPPORTED_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp"}


def _build_pipeline_options():
    options = PdfPipelineOptions()

    # OCR only fills in pages/regions that lack a native PDF text layer
    # (force_full_page_ocr defaults to False) - digital PDFs skip OCR
    # entirely and just reuse their embedded text, which is both faster and
    # more accurate than re-reading rendered pixels.
    options.do_ocr = True
    options.ocr_options = EasyOcrOptions(use_gpu=GPU_AVAILABLE, lang=["en"])

    # Tables aren't figures, so their text is still extracted.
    options.do_table_structure = True
    options.table_structure_options.mode = TableFormerMode.ACCURATE

    # We only want text - figures/pictures are never classified, described,
    # or otherwise analyzed, and we don't bother materializing image crops
    # for them since the response never includes picture content.
    options.do_picture_classification = False
    options.do_picture_description = False
    options.generate_picture_images = False
    options.generate_page_images = False

    options.accelerator_options = AcceleratorOptions(
        device=AcceleratorDevice.CUDA if GPU_AVAILABLE else AcceleratorDevice.CPU,
    )
    return options


def _build_converter():
    pipeline_options = _build_pipeline_options()
    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options),
            InputFormat.IMAGE: ImageFormatOption(pipeline_options=pipeline_options),
        }
    )


def _smoke_test(conv):
    """Runs a tiny real conversion at import time so a broken install/model
    download fails fast with a clear message instead of on the first
    request."""
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        Image.new("RGB", (200, 80), color="white").save(tmp.name)
        tmp_path = tmp.name
    try:
        conv.convert(tmp_path)
    finally:
        os.remove(tmp_path)


print("Loading Docling models (downloading weights on first run)...")
try:
    converter = _build_converter()
    _smoke_test(converter)
    print("Models loaded!")
except Exception as e:
    print(f"\nFailed to load/initialize Docling models.\nOriginal error: {e}\n")
    raise


def _bbox_of(item):
    if not item.prov:
        return None
    box = item.prov[0].bbox
    return [round(box.l, 2), round(box.t, 2), round(box.r, 2), round(box.b, 2)]


def _page_of(item):
    if not item.prov:
        return None
    return item.prov[0].page_no


def _table_to_text(table):
    try:
        try:
            df = table.export_to_dataframe()
        except TypeError:
            df = table.export_to_dataframe(table)
        return " ".join(str(v) for v in df.values.flatten() if str(v) != "nan")
    except Exception:
        return ""


def extract_page_intelligence(docling_document):
    """
    Walks the parsed document and returns categorized content (layout, tables, figures), 
    grouped by page.
    """
    pages = {}

    def get_page(page_no):
        if page_no not in pages:
            pages[page_no] = {"layout": [], "tables": [], "figures": []}
        return pages[page_no]

    for item in docling_document.texts:
        page_no = _page_of(item)
        if page_no is None:
            continue
        get_page(page_no)["layout"].append({
            "type": item.label.name if hasattr(item, "label") else "TEXT",
            "text": item.text,
            "confidence": round(float(getattr(item, "confidence", 1.0)), 4) if hasattr(item, "confidence") else 1.0,
            "bounding_box": _bbox_of(item),
        })

    for table in docling_document.tables:
        page_no = _page_of(table)
        if page_no is None:
            continue
        flat_text = _table_to_text(table)
        html_content = ""
        try:
            html_content = table.export_to_html()
        except Exception:
            pass
            
        get_page(page_no)["tables"].append({
            "text": flat_text,
            "html": html_content,
            "bounding_box": _bbox_of(table),
        })
        
    for pic in docling_document.pictures:
        page_no = _page_of(pic)
        if page_no is None:
            continue
        get_page(page_no)["figures"].append({
            "type": pic.label.name if hasattr(pic, "label") else "PICTURE",
            "bounding_box": _bbox_of(pic),
        })

    max_page = max(pages.keys(), default=0)
    return [
        {
            "page": page_no,
            "layout": pages.get(page_no, {}).get("layout", []),
            "tables": pages.get(page_no, {}).get("tables", []),
            "figures": pages.get(page_no, {}).get("figures", []),
        }
        for page_no in range(1, max_page + 1)
    ]


@app.post("/extract")
async def extract_document(file: UploadFile = File(...)):
    """
    Endpoint to receive a PDF or Image, perform OCR/text-extraction only on
    text (and table) regions, and return the exact text and confidence
    scores. Bounding boxes are [left, top, right, bottom] rectangles in PDF
    page coordinates (docling reports layout as rectangles, not polygons).
    """
    contents = await file.read()
    filename = file.filename
    suffix = os.path.splitext(filename.lower())[1]

    request_logger.info(f"/extract received file='{filename}' size={len(contents)}B")

    if suffix not in SUPPORTED_SUFFIXES:
        request_logger.info(f"/extract rejected file='{filename}' reason='unsupported format {suffix}'")
        raise HTTPException(status_code=400, detail="Unsupported file format. Use PDF, PNG, JPEG, etc.")

    tmp_path = None
    start = time.monotonic()
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(contents)
            tmp_path = tmp.name

        conv_result = converter.convert(tmp_path)
        results = extract_page_intelligence(conv_result.document)
    except HTTPException:
        raise
    except Exception as e:
        request_logger.info(f"/extract failed file='{filename}' error='{e}'")
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)

    duration_s = time.monotonic() - start
    tables = sum(len(p["tables"]) for p in results)
    figures = sum(len(p["figures"]) for p in results)
    request_logger.info(
        f"/extract completed file='{filename}' pages={len(results)} "
        f"tables={tables} figures={figures} took={duration_s:.2f}s"
    )

    return {
        "filename": filename,
        "total_pages": len(results),
        "data": results,
    }


if __name__ == "__main__":
    if NGROK_AUTH_TOKEN == "YOUR_NGROK_AUTH_TOKEN_HERE":
        print("WARNING: You have not set your NGROK_AUTH_TOKEN. Ngrok might fail to connect or have session limits.")
    else:
        ngrok.set_auth_token(NGROK_AUTH_TOKEN)

    # Kill any tunnels left over from a previous run of this cell - on the
    # free ngrok plan a stale tunnel will otherwise make the new connect
    # attempt fail with "session limit reached".
    ngrok.kill()

    # Establish ngrok tunnel
    port = 8000
    public_url = ngrok.connect(port).public_url

    print(f"\n{'='*60}")
    print(f"API is live!")
    print(f"POST API URL: {public_url}/extract")
    print(f"Interactive Docs (Swagger UI): {public_url}/docs")
    print(f"  (Use the /docs link to test file uploads directly from your browser)")
    print(f"{'='*60}\n")

    # Colab's Jupyter kernel already has an event loop running, and on
    # Python 3.11+ uvicorn.run()'s internal asyncio.run() call rejects that
    # outright (nest_asyncio only patches run_until_complete, not that
    # top-level check). So drive the server via run_until_complete directly.
    nest_asyncio.apply()
    config = uvicorn.Config(app, host="0.0.0.0", port=port)
    server = uvicorn.Server(config)
    loop = asyncio.get_event_loop()
    loop.run_until_complete(server.serve())
