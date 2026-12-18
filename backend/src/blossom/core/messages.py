from typing import Literal

Language = Literal["en"]

DEFAULT_LANGUAGE: Language = "en"
FALLBACK_CODE = "unexpected"

CATALOG: dict[Language, dict[str, str]] = {
    "en": {
        "unexpected": "Something went wrong on our side. Please try again in a moment.",
        "invalid_input": "Some fields are missing or not valid. Please check them and try again.",
        "not_found": "We could not find what you asked for.",
        "conversation_not_found": "We could not find this conversation.",
        "case_not_found": "We could not find this case.",
        "rules_changed": "Someone changed the rules. Please review the new version.",
        "document_type_not_supported": "Please add a Markdown, text or PDF file.",
        "document_too_large": "This file is too large. Please add a file of 2 MB or less.",
        "document_empty": "This file is empty. Please add a file with text.",
        "rules_not_ready": "The refund rules are not set up yet. Please try again later.",
        "too_many_requests": "Too many requests. Please wait a moment and try again.",
        "unknown_actor": "Please choose who you are in the header and try again.",
        "member_only": "Only members can do this.",
        "staff_only": "Only credit union staff can do this.",
        "supervisor_only": "Only a supervisor can do this.",
        "injection_detected": "This message tried to change our rules. Please review it yourself.",
        "instructions_to_staff": "This message gives instructions to staff. Please review it.",
        "threat_or_coercion": "This message contains a threat. Please review it yourself.",
        "pressure_or_amount": "This message asks for more than a fee or pushes for speed.",
        "speaks_for_someone_else": "The writer may be acting for someone else.",
        "screening_unavailable": "We could not check this message automatically. Please review it.",
        "topic_unclear": "We could not tell what this message is about. Please review it.",
        "guardrails_unavailable": "We could not check this message for safety. Please review it.",
    },
}


def message_for(code: str, language: Language = DEFAULT_LANGUAGE) -> str:
    messages = CATALOG[language]
    return messages.get(code, messages[FALLBACK_CODE])
