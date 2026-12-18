HTTP_UNAUTHORIZED = 401
HTTP_FORBIDDEN = 403
HTTP_NOT_FOUND = 404
HTTP_CONFLICT = 409
HTTP_UNPROCESSABLE = 422
HTTP_UNAVAILABLE = 503


class DomainError(Exception):
    status = HTTP_UNPROCESSABLE

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code
        self.details: dict[str, str] = {}


class Unauthorized(DomainError):
    status = HTTP_UNAUTHORIZED


class Forbidden(DomainError):
    status = HTTP_FORBIDDEN


class NotFound(DomainError):
    status = HTTP_NOT_FOUND


class Conflict(DomainError):
    status = HTTP_CONFLICT


class InvalidInput(DomainError):
    status = HTTP_UNPROCESSABLE


class IdempotencyMismatch(DomainError):
    status = HTTP_UNPROCESSABLE


class Unavailable(DomainError):
    status = HTTP_UNAVAILABLE


class NotAnEvalDatabase(ValueError):
    """A reset may empty only a database whose name marks it as an eval database."""


class TypedDecisionsUnavailable(Exception):
    pass


class TransientDependencyError(Exception):
    """An outside service failed in a way that a retry can fix (outage, timeout, 5xx)."""


class RejectedByDependency(Exception):
    """An outside service refused the call (4xx). The same call fails again, so do not retry."""
