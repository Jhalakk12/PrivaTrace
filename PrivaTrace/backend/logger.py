"""
Structured JSON logger for PrivaTrace.

Produces ECS-inspired (Elastic Common Schema) JSON log lines that are directly
ingestible by SIEM platforms: Splunk, Elastic SIEM, Microsoft Sentinel,
IBM QRadar, and any log aggregator that parses structured JSON (e.g. Logstash,
Fluentd, AWS CloudWatch Logs Insights).

Output example:
  {
    "@timestamp": "2026-04-04T10:30:00.123Z",
    "log.level": "INFO",
    "service.name": "privatrace",
    "log.logger": "privatrace.main",
    "event.action": "file_analyzed",
    "event.outcome": "success",
    "message": "PII analysis complete",
    "file.name": "report.pdf",
    "labels.entity_count": 7
  }

Usage:
    from logger import get_logger
    log = get_logger(__name__)

    log.info("file_analyzed", extra={
        "event_action": "file_analyzed",
        "event_outcome": "success",
        "file_name": "report.pdf",
        "entity_count": 7,
    })
"""

import json
import logging
import os
import sys
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# Configuration from environment
# ---------------------------------------------------------------------------

_SERVICE_NAME = os.getenv("SERVICE_NAME", "privatrace")
_LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# ---------------------------------------------------------------------------
# ECS field-name mapping: Python identifier → ECS dotted key
# These extra fields will be renamed in the JSON output to their ECS equivalents.
# ---------------------------------------------------------------------------

_ECS_RENAMES: dict[str, str] = {
    "event_action":   "event.action",
    "event_outcome":  "event.outcome",
    "file_name":      "file.name",
    "error_message":  "error.message",
    "error_type":     "error.type",
    "http_method":    "http.request.method",
    "http_path":      "url.path",
    "http_status":    "http.response.status_code",
    "duration_ms":    "event.duration_ms",
    "s3_key":         "cloud.object.key",
    "s3_bucket":      "cloud.object.bucket",
}

# Standard LogRecord attributes that must never appear as extra fields
_STDLIB_ATTRS = frozenset({
    "args", "created", "exc_info", "exc_text", "filename", "funcName",
    "levelname", "levelno", "lineno", "message", "module", "msecs",
    "msg", "name", "pathname", "process", "processName", "relativeCreated",
    "stack_info", "thread", "threadName", "taskName",
})


# ---------------------------------------------------------------------------
# JSON Formatter
# ---------------------------------------------------------------------------

class _JsonFormatter(logging.Formatter):
    """Format a log record as a single-line JSON object."""

    def format(self, record: logging.LogRecord) -> str:
        record.message = record.getMessage()

        doc: dict = {
            "@timestamp": (
                datetime.fromtimestamp(record.created, tz=timezone.utc)
                .strftime("%Y-%m-%dT%H:%M:%S.")
                + f"{record.msecs:03.0f}Z"
            ),
            "log.level":    record.levelname,
            "service.name": _SERVICE_NAME,
            "log.logger":   record.name,
            "message":      record.message,
        }

        # Merge ECS-renamed and passthrough extra fields
        for key, val in record.__dict__.items():
            if key in _STDLIB_ATTRS:
                continue
            ecs_key = _ECS_RENAMES.get(key, key)
            doc[ecs_key] = val

        # Structured exception info (never include raw stack in "message")
        if record.exc_info and record.exc_info[0] is not None:
            doc["error.type"]        = record.exc_info[0].__name__
            doc["error.message"]     = str(record.exc_info[1])
            doc["error.stack_trace"] = self.formatException(record.exc_info)

        return json.dumps(doc, default=str)


# ---------------------------------------------------------------------------
# One-time root setup
# ---------------------------------------------------------------------------

def _configure() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_JsonFormatter())

    root = logging.getLogger("privatrace")
    root.setLevel(getattr(logging, _LOG_LEVEL, logging.INFO))
    if not root.handlers:          # prevent duplicate handlers on reload
        root.addHandler(handler)
    root.propagate = False

    # Quiet noisy third-party loggers; they still emit on WARNING+
    for _name in ("uvicorn.access", "boto3", "botocore", "urllib3",
                  "presidio_analyzer", "presidio_anonymizer"):
        logging.getLogger(_name).setLevel(logging.WARNING)


_configure()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_logger(name: str) -> logging.Logger:
    """
    Return a child logger under the 'privatrace' namespace.

    Args:
        name: Typically ``__name__`` of the calling module.

    Returns:
        A :class:`logging.Logger` configured to emit structured JSON.
    """
    return logging.getLogger(f"privatrace.{name}")
