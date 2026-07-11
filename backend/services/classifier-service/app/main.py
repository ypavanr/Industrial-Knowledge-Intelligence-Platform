from fastapi import FastAPI

from shared.config import get_settings
from shared.logging import configure_logging, get_logger
from shared.worker import run_worker_service

configure_logging(service_name="classifier-service", level=get_settings().log_level)
logger = get_logger(__name__)

from app.api.routes import router  # noqa: E402
from app.consumer import start_consuming  # noqa: E402

app = FastAPI(
    title="Classifier Service",
    version="0.1.0",
    description="Consumes document.parsed/document.ocr_complete, classifies via a pluggable LLM "
    "provider (Anthropic/OpenAI/Ollama), and publishes document.classified.",
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "classifier-service"}


app.include_router(router)


if __name__ == "__main__":
    run_worker_service(app, start_consuming)
