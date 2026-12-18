from typing import Literal

Language = Literal["en"]

DEFAULT_LANGUAGE: Language = "en"
FALLBACK_CODE = "unexpected"

CATALOG: dict[Language, dict[str, str]] = {
    "en": {
        "unexpected": "Something went wrong on our side. Please try again in a moment.",
        "invalid_input": "Some fields are missing or not valid. Please check them and try again.",
        "not_found": "We could not find what you asked for.",
        "too_many_requests": "Too many requests. Please wait a moment and try again.",
    },
}


def message_for(code: str, language: Language = DEFAULT_LANGUAGE) -> str:
    messages = CATALOG[language]
    return messages.get(code, messages[FALLBACK_CODE])
