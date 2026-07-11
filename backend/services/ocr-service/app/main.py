from fastapi import FastAPI

from shared.config import get_settings
from shared.logging import configure_logging, get_logger
from shared.worker import run_worker_service

configure_logging(service_name="ocr-service", level=get_settings().log_level)
logger = get_logger(__name__)

from app.api.routes import router  # noqa: E402
from app.consumer import start_consuming  # noqa: E402

app = FastAPI(
    title="OCR Service",
    version="0.1.0",
    description="Consumes document.needs_ocr, runs Tesseract OCR per page, and publishes document.ocr_complete.",
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "ocr-service"}


app.include_router(router)


if __name__ == "__main__":
    run_worker_service(app, start_consuming)
