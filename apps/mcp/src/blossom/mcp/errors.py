from collections.abc import Iterator
from contextlib import contextmanager

from fastmcp.exceptions import ToolError

from blossom.core.errors import DomainError
from blossom.core.messages import message_for

NEXT_STEP = {
    "case_not_found": "Call find_cases to get valid ids.",
    "document_not_found": "Read the policy documents list for valid ids.",
    "request_changed": "The case changed. Call get_case and review it again.",
    "rules_changed_acknowledge": "Read the new rules, then call again with "
    "acknowledged_rule_change=true.",
    "refund_request_not_found": "Call rerun_investigation to let the agent draft a request.",
    "run_already_active": "Wait for the running investigation, then call get_case.",
    "case_cannot_run": "Call get_case to see the status of the case.",
    "supervisor_only": "Ask an admin to do this.",
}


@contextmanager
def domain_errors() -> Iterator[None]:
    """A domain failure becomes a tool error the agent can act on: what failed, what next."""
    try:
        yield
    except DomainError as exc:
        next_step = NEXT_STEP.get(exc.code)
        message = message_for(exc.code)
        raise ToolError(f"{message} {next_step}" if next_step else message) from exc
