from blossom.core.errors import Conflict, InvalidInput, TransientDependencyError, Unavailable


class RulesChanged(Conflict):
    def __init__(self) -> None:
        super().__init__("rules_changed")


class NoActiveRuleSet(Unavailable):
    def __init__(self) -> None:
        super().__init__("rules_not_ready")


class DocumentRejected(InvalidInput):
    pass


class DocumentUnreadable(Exception):
    pass


class EmbeddingsUnavailable(TransientDependencyError):
    pass
