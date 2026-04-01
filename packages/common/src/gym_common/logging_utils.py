"""Structured logging helpers with correlation IDs and redaction."""

from __future__ import annotations

import contextvars
import logging
from typing import Any
from uuid import uuid4

_correlation_id: contextvars.ContextVar[str] = contextvars.ContextVar(
    "gym_correlation_id",
    default="-",
)
_configured = False
_SENSITIVE_KEYS = {
    "phone_number",
    "support_phone",
    "whatsapp_number",
    "message_text",
    "message_body",
    "note",
    "summary",
}


class CorrelationIdFilter(logging.Filter):
    """Attach the current correlation ID to each log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Populate the `correlation_id` field."""

        record.correlation_id = _correlation_id.get()
        return True


def configure_logging() -> None:
    """Configure basic structured logging once per process."""

    global _configured
    if _configured:
        return
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] [corr=%(correlation_id)s] %(message)s",
    )
    for handler in logging.getLogger().handlers:
        handler.addFilter(CorrelationIdFilter())
    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger."""

    configure_logging()
    return logging.getLogger(name)


def set_correlation_id(value: str | None = None) -> str:
    """Set and return the correlation ID for the current context."""

    correlation_id = value or str(uuid4())
    _correlation_id.set(correlation_id)
    return correlation_id


def get_correlation_id() -> str:
    """Return the current correlation ID."""

    return _correlation_id.get()


def redact_payload(value: Any) -> Any:
    """Redact sensitive values before logging."""

    if isinstance(value, dict):
        return {
            key: ("[REDACTED]" if key in _SENSITIVE_KEYS else redact_payload(item))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact_payload(item) for item in value]
    return value


def log_event(logger: logging.Logger, event: str, **payload: Any) -> None:
    """Emit a structured log event with redacted payload data."""

    logger.info("%s %s", event, redact_payload(payload))

