import logging
import re
from collections.abc import Callable

HIDDEN = "[hidden]"
NOT_A_NUMBER_NEIGHBOUR_BEFORE = r"(?<![\w-])"
NOT_A_NUMBER_NEIGHBOUR_AFTER = r"(?![\w-])"

VALIDATION_INPUT = re.compile(r"input_value=.*?(?=, input_type=)", re.DOTALL)
LEFTOVER_VALIDATION_INPUT = re.compile(r"input_value=(?!\[hidden\])\S+")
SQL_PARAMETERS = re.compile(r"\[parameters: .*?\]", re.DOTALL)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
SSN = re.compile(
    NOT_A_NUMBER_NEIGHBOUR_BEFORE + r"\d{3}-\d{2}-\d{4}" + NOT_A_NUMBER_NEIGHBOUR_AFTER
)
# 13 or more digits, in groups split by one space or dash, as people type card numbers.
CARD_NUMBER = re.compile(
    NOT_A_NUMBER_NEIGHBOUR_BEFORE + r"(?:\d[ -]?){12,}\d" + NOT_A_NUMBER_NEIGHBOUR_AFTER
)
CARD_MIN_DIGITS = 13
CARD_MAX_DIGITS = 19
PHONE = re.compile(
    NOT_A_NUMBER_NEIGHBOUR_BEFORE
    + r"(?:\+\d{1,3}[\s.-]?)?(?:\(\d{3}\)\s?|\d{3}[\s.-])\d{3}[\s.-]\d{4}"
    + NOT_A_NUMBER_NEIGHBOUR_AFTER
)
INTERNATIONAL_PHONE = re.compile(
    NOT_A_NUMBER_NEIGHBOUR_BEFORE
    + r"\+\d{1,3}(?:[\s.-]?\d{1,4}){2,5}"
    + NOT_A_NUMBER_NEIGHBOUR_AFTER
)
NOT_A_TIME_OR_DECIMAL_BEFORE = r"(?<![\w-])(?<!\d[.:])"
NOT_A_DECIMAL_AFTER = r"(?![\w-]|\.\d)"
LONG_DIGIT_RUN = re.compile(NOT_A_TIME_OR_DECIMAL_BEFORE + r"\d{6,}" + NOT_A_DECIMAL_AFTER)


def _passes_luhn(digits: str) -> bool:
    total = 0
    for position, digit in enumerate(reversed(digits)):
        value = int(digit)
        if position % 2 == 1:
            value = value * 2 - 9 if value > 4 else value * 2
        total += value
    return total % 10 == 0


def _holds_card_number(digits: str) -> bool:
    # Check every card-length window: a card number next to more digits must still hide.
    return any(
        _passes_luhn(digits[start : start + length])
        for length in range(CARD_MIN_DIGITS, min(CARD_MAX_DIGITS, len(digits)) + 1)
        for start in range(len(digits) - length + 1)
    )


def _hide_card_number(match: re.Match[str]) -> str:
    digits = re.sub(r"\D", "", match.group())
    return HIDDEN if _holds_card_number(digits) else match.group()


REPLACEMENTS: tuple[tuple[re.Pattern[str], str | Callable[[re.Match[str]], str]], ...] = (
    (VALIDATION_INPUT, f"input_value={HIDDEN}"),
    (LEFTOVER_VALIDATION_INPUT, f"input_value={HIDDEN}"),
    (SQL_PARAMETERS, f"[parameters: {HIDDEN}]"),
    (EMAIL, HIDDEN),
    # Before the phone shapes, so they cannot take part of a card number or an SSN.
    (CARD_NUMBER, _hide_card_number),
    (SSN, HIDDEN),
    (INTERNATIONAL_PHONE, HIDDEN),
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


def _redact_value(logged: object) -> object:
    if isinstance(logged, str):
        return redact(logged)
    if isinstance(logged, dict):
        return {key: _redact_value(nested) for key, nested in logged.items()}
    if isinstance(logged, list | tuple):
        return [_redact_value(nested) for nested in logged]
    return logged


class RedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(_redact_value(argument) for argument in record.args)
        elif isinstance(record.args, dict):
            record.args = {key: _redact_value(argument) for key, argument in record.args.items()}
        for key, extra in list(vars(record).items()):
            if key not in TRUSTED_RECORD_KEYS:
                setattr(record, key, _redact_value(extra))
        return True
