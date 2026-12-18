from blossom.core.errors import Conflict, Unavailable


class RulesChanged(Conflict):
    def __init__(self) -> None:
        super().__init__("rules_changed")


class NoActiveRuleSet(Unavailable):
    def __init__(self) -> None:
        super().__init__("rules_not_ready")
