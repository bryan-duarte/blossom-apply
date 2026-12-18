class DatasetError(ValueError):
    """A golden file has a line that does not parse, or the set breaks a balance rule."""


class CaseRunError(Exception):
    """One case could not finish. The run records it as a failed case and goes on."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class UnsupportedJudgeQuestion(TypeError):
    """The Jev judge answers yes-or-no questions only."""
