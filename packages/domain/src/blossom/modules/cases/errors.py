from blossom.core.errors import InvalidInput, NotFound


class CaseNotFound(NotFound):
    def __init__(self) -> None:
        super().__init__("case_not_found")


class InvalidQueueCursor(InvalidInput):
    def __init__(self) -> None:
        super().__init__("invalid_queue_cursor")
