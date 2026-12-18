import json
import logging
from datetime import UTC, datetime

from blossom.core.observability import METRICS_LOGGER, ContextFilter
from blossom.core.redaction import RedactionFilter, redact

STANDARD_RECORD_FIELDS = frozenset(vars(logging.makeLogRecord({})))


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        event = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "event": record.getMessage(),
        }
        event.update(
            {key: value for key, value in vars(record).items() if key not in STANDARD_RECORD_FIELDS}
        )
        if record.exc_info:
            event["exception"] = redact(self.formatException(record.exc_info))
        return json.dumps(event, default=str)


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    handler.addFilter(ContextFilter())
    handler.addFilter(RedactionFilter())
    logging.basicConfig(level=level, handlers=[handler], force=True)
    _configure_metrics_logger()


def _configure_metrics_logger() -> None:
    metrics_handler = logging.StreamHandler()
    metrics_handler.setFormatter(logging.Formatter("%(message)s"))
    metrics_logger = logging.getLogger(METRICS_LOGGER)
    metrics_logger.handlers = [metrics_handler]
    metrics_logger.setLevel(logging.INFO)
    metrics_logger.propagate = False


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
