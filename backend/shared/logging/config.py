"""Structured JSON logging shared across all services."""
import json
import logging
import sys
import time
from typing import Any


class JSONFormatter(logging.Formatter):
    def __init__(self, service_name: str):
        super().__init__()
        self.service_name = service_name

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)),
            "level": record.levelname,
            "service": self.service_name,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        extra = getattr(record, "extra_fields", None)
        if extra:
            payload.update(extra)

        return json.dumps(payload, default=str)


class _ExtraAdapter(logging.LoggerAdapter):
    """Allows logger.info("msg", document_id=..., stage=...) style calls."""

    def process(self, msg, kwargs):
        extra_fields = {k: v for k, v in kwargs.items() if k != "exc_info"}
        exc_info = kwargs.get("exc_info")
        new_kwargs: dict[str, Any] = {"extra": {"extra_fields": extra_fields}}
        if exc_info is not None:
            new_kwargs["exc_info"] = exc_info
        return msg, new_kwargs


def configure_logging(service_name: str, level: str = "INFO") -> None:
    root = logging.getLogger()
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter(service_name))
    root.addHandler(handler)
    root.setLevel(level)

    # Quiet down noisy third-party loggers by default.
    for noisy in ("pika", "urllib3", "botocore"):
        logging.getLogger(noisy).setLevel("WARNING")


def get_logger(name: str) -> _ExtraAdapter:
    return _ExtraAdapter(logging.getLogger(name), {})
