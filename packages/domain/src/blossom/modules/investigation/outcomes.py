from uuid import UUID

from blossom.modules.investigation.contract import RunOutcome


class RunOutcomes:
    def __init__(self) -> None:
        self._by_run: dict[UUID, RunOutcome] = {}

    def record(self, run_id: UUID, outcome: RunOutcome) -> None:
        self._by_run.setdefault(run_id, outcome)

    def take(self, run_id: UUID) -> RunOutcome | None:
        return self._by_run.pop(run_id, None)
