from blossom.core.errors import NotFound


class CaseNotFound(NotFound):
    def __init__(self) -> None:
        super().__init__("case_not_found")
