from blossom.core.errors import (
    Conflict,
    Forbidden,
    InvalidInput,
    NotFound,
    TransientDependencyError,
    Unavailable,
)


class RulesChanged(Conflict):
    def __init__(self) -> None:
        super().__init__("rules_changed")


class NoActiveRuleSet(Unavailable):
    def __init__(self) -> None:
        super().__init__("rules_not_ready")


class DocumentRejected(InvalidInput):
    pass


class DocumentNotFound(NotFound):
    def __init__(self) -> None:
        super().__init__("document_not_found")


class DocumentNotPendingReview(Conflict):
    def __init__(self) -> None:
        super().__init__("document_not_pending_review")


class DocumentSelfApproval(Forbidden):
    def __init__(self) -> None:
        super().__init__("document_self_approval")


class DocumentUnreadable(Exception):
    pass


class EmbeddingsUnavailable(TransientDependencyError):
    pass
