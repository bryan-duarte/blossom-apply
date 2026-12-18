import json
import logging
import time
from contextvars import ContextVar
from typing import Literal

METRICS_NAMESPACE = "blossom-refunds"
METRICS_LOGGER = "blossom.metrics"
MILLISECONDS_PER_SECOND = 1000

MetricUnit = Literal["Milliseconds", "Count", "None"]
ContextKey = Literal["request_id", "run_id", "case_id"]

_CONTEXT: dict[ContextKey, ContextVar[str | None]] = {
    "request_id": ContextVar("request_id", default=None),
    "run_id": ContextVar("run_id", default=None),
    "case_id": ContextVar("case_id", default=None),
}

logger = logging.getLogger(__name__)


def bind(
    *,
    request_id: object | None = None,
    run_id: object | None = None,
    case_id: object | None = None,
) -> None:
    values: dict[ContextKey, object | None] = {
        "request_id": request_id,
        "run_id": run_id,
        "case_id": case_id,
    }
    for key, raw_value in values.items():
        _CONTEXT[key].set(str(raw_value) if raw_value is not None else None)


def bind_run(run_id: object, case_id: object) -> None:
    _CONTEXT["run_id"].set(str(run_id))
    _CONTEXT["case_id"].set(str(case_id))


def current_context() -> dict[str, str]:
    return {key: bound for key, var in _CONTEXT.items() if (bound := var.get()) is not None}


def elapsed_ms(started_at: float) -> int:
    return int((time.monotonic() - started_at) * MILLISECONDS_PER_SECOND)


class ContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        for key, bound in current_context().items():
            setattr(record, key, bound)
        return True


def emit_metric(
    event: str,
    dimensions: dict[str, str],
    metrics: dict[str, tuple[float, MetricUnit]],
) -> None:
    """Write one CloudWatch Embedded Metric Format line. A metric error never stops the caller."""
    try:
        dimension_values = {"event": event, **dimensions}
        line = {
            "_aws": {
                "Timestamp": int(time.time() * MILLISECONDS_PER_SECOND),
                "CloudWatchMetrics": [
                    {
                        "Namespace": METRICS_NAMESPACE,
                        "Dimensions": [list(dimension_values)],
                        "Metrics": [
                            {"Name": name, "Unit": unit} for name, (_, unit) in metrics.items()
                        ],
                    }
                ],
            },
            **current_context(),
            **dimension_values,
            **{name: amount for name, (amount, _) in metrics.items()},
        }
        logging.getLogger(METRICS_LOGGER).info(json.dumps(line, default=str))
    except Exception:
        logger.warning("metric_not_written", extra={"metric_event": event})
