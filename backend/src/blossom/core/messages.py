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
        "fee_not_found": "We could not find a Courtesy Pay fee in the 30 days before the message.",
        "fee_ambiguous": "Fees posted on more than one day. Please check which one is meant.",
        "deposit_did_not_cover": "No deposit arrived that day to cover the payment.",
        "refund_limit_reached": "The member already had the maximum number of refunds this year.",
        "unpaid_debts": "The member has unpaid debts.",
        "fraud_flag": "The member has a fraud flag. A person must check this request.",
        "screening_risk": "The message showed signs that need a person to check it.",
        "low_agent_confidence": "The assistant was not sure enough about this case.",
        "rule_error": "One check could not run. Please check this rule yourself.",
        "fee_mismatch": "The fees in the request are not the fees on the account.",
        "rules_need_a_person": "The rules say a person must check this case.",
        "rules_block_refund": "The rules do not allow a refund for this case.",
        "rules_allow_refund": "The rules allow a refund, so a decline needs a person to check it.",
        "citation_not_found": "One quote did not match our documents, so we removed it.",
        "evidence_check_unavailable": "The second check of the evidence did not run.",
        "evidence_check_disagrees": "A second check does not agree with the recommendation.",
        "evidence_unclear": "A second check was not sure about the recommendation.",
        "run_already_active": "The assistant is already working on this case.",
        "case_transition_not_allowed": "This case cannot do that right now.",
        "case_state_changed": "Someone changed this case. Please reload it and try again.",
        "case_cannot_run": "The assistant cannot work on this case right now.",
        "run_interrupted": "The assistant stopped before it finished. Please review this case.",
        "assistant_unavailable": (
            "The assistant could not finish. Please review this case yourself."
        ),
        "run_timed_out": "The assistant took too long. Please review this case yourself.",
        "run_limit_reached": "The assistant needed too many steps. Please review this case.",
        "run_failed": "The assistant could not finish. Please review this case yourself.",
        "run_ended_without_outcome": "The assistant did not reach a decision. Please review it.",
        "handoff_fee_not_found": "The assistant could not find the fee the member means.",
        "handoff_fee_ambiguous": "The assistant could not tell which fee the member means.",
        "handoff_fraud_flag": "The member has a fraud flag, so a person must decide.",
        "handoff_rules_need_a_person": "The rules say a person must check this case.",
        "handoff_tool_unavailable": "Some information was not available. Please review this case.",
        "handoff_member_unclear": "The request of the member is not clear. Please review it.",
        "handoff_other": "The assistant asks you to review this case.",
        "already_decided": "Someone already decided this case.",
        "request_changed": "This request changed. Please review the new version.",
        "rules_changed_acknowledge": "The rules changed after this check. Please confirm to go on.",
        "refund_request_not_found": "This case has no request to decide yet.",
        "idempotency_key_missing": "Please try again. The request was missing a key.",
        "idempotency_key_invalid": "Please try again. The request key was not valid.",
        "idempotency_key_reused": "This action was already sent with different details.",
        "request_in_progress": "Your previous action is still being saved. Please wait.",
        "rejected_by_staff": "A team member rejected the request. Please review this case.",
        "decision_refund_approved": "Refund approved. The member gets your reply after the refund.",
        "decision_decline_sent": "Decline approved. The member gets your reply.",
        "decision_sent_to_supervisor": "Sent to a supervisor for the second approval.",
        "decision_rejected": "Request rejected. The case is back in your list.",
        "case_not_open_for_request": "This case cannot get a new request right now.",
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
