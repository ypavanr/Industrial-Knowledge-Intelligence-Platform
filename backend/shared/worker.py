"""Every worker service (parser/OCR/classifier/metadata) runs the same shape:
a FastAPI app for health/status/manual-retry, plus a queue consumer loop.
They run as two threads in one process/container so docker-compose keeps a
single healthcheckable PID per service."""
import threading
from collections.abc import Callable

import uvicorn
from fastapi import FastAPI


def run_worker_service(app: FastAPI, start_consumer: Callable[[], None], port: int = 8000) -> None:
    thread = threading.Thread(target=start_consumer, daemon=True, name="queue-consumer")
    thread.start()
    uvicorn.run(app, host="0.0.0.0", port=port)
