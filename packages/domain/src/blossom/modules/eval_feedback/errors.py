from blossom.core.errors import Conflict, NotFound


class CandidateNotFound(NotFound):
    def __init__(self) -> None:
        super().__init__("candidate_not_found")


class CandidateNotReviewable(Conflict):
    def __init__(self) -> None:
        super().__init__("candidate_not_reviewable")


class DrafterUnavailable(Exception):
    """The drafting model could not answer: no key, an outage or a timeout. A retry can fix it."""
