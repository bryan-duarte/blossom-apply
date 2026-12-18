import logging
import re

HIDDEN = "[hidden]"
NOT_A_NUMBER_NEIGHBOUR_BEFORE = r"(?<![\w-])"
NOT_A_NUMBER_NEIGHBOUR_AFTER = r"(?![\w-])"

VALIDATION_INPUT = re.compile(r"input_value=.*?(?=, input_type=)", re.DOTALL)
LEFTOVER_VALIDATION_INPUT = re.compile(r"input_value=(?!\[hidden\])\S+")
SQL_PARAMETERS = re.compile(r"\[parameters: .*?\]", re.DOTALL)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(
    NOT_A_NUMBER_NEIGHBOUR_BEFORE
    + r"(?:\+\d{1,3}[\s.-]?)?(?:\(\d{3}\)\s?|\d{3}[\s.-])\d{3}[\s.-]\d{4}"
    + NOT_A_NUMBER_NEIGHBOUR_AFTER
)
LONG_DIGIT_RUN = re.compile(
    NOT_A_NUMBER_NEIGHBOUR_BEFORE + r"\d{6,}" + NOT_A_NUMBER_NEIGHBOUR_AFTER
)

REPLACEMENTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (VALIDATION_INPUT, f"input_value={HIDDEN}"),
    (LEFTOVER_VALIDATION_INPUT, f"input_value={HIDDEN}"),
    (SQL_PARAMETERS, f"[parameters: {HIDDEN}]"),
    (EMAIL, HIDDEN),
    (PHONE, HIDDEN),
    (LONG_DIGIT_RUN, HIDDEN),
)
TRUSTED_RECORD_KEYS = frozenset(
    {
        *vars(logging.makeLogRecord({})),
        "request_id",
        "run_id",
        "case_id",
    }
)


def redact(text: str) -> str:
    for pattern, replacement in REPLACEMENTS:
        text = pattern.sub(replacement, text)
    return text


class RedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(
                redact(argument) if isinstance(argument, str) else argument
                for argument in record.args
            )
        for key, extra in list(vars(record).items()):
            if key not in TRUSTED_RECORD_KEYS and isinstance(extra, str):
                setattr(record, key, redact(extra))
        return True
