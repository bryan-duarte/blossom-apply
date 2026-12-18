from uuid import UUID

from blossom.core.errors import Conflict, InvalidInput


class RunAlreadyActive(Conflict):
    def __init__(self, active_run_id: UUID | None) -> None:
        super().__init__("run_already_active")
        self.details = {"active_run_id": str(active_run_id)} if active_run_id else {}


class CaseCannotRun(Conflict):
    def __init__(self) -> None:
        super().__init__("case_cannot_run")


class QuestionBlocked(InvalidInput):
    def __init__(self) -> None:
        super().__init__("question_blocked")
