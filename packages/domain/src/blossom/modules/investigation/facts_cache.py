from uuid import UUID

from blossom.modules.refund_rules.contract import RefundFacts


class RunFactsCache:
    """The refund facts of each run, per rule-set version, for the life of the run.

    The tools of one run read the same facts, so the facts the agent sees are the facts
    that the request saves. The runner calls forget() when the run ends.
    """

    def __init__(self) -> None:
        self._facts: dict[tuple[UUID, int], RefundFacts] = {}

    def get(self, run_id: UUID, rules_version: int) -> RefundFacts | None:
        return self._facts.get((run_id, rules_version))

    def put(self, run_id: UUID, rules_version: int, facts: RefundFacts) -> None:
        self._facts[(run_id, rules_version)] = facts

    def forget(self, run_id: UUID) -> None:
        for key in [key for key in self._facts if key[0] == run_id]:
            del self._facts[key]
