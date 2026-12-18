from blossom.core.errors import Conflict


class AlreadyDecided(Conflict):
    def __init__(self) -> None:
        super().__init__("already_decided")


class RequestChanged(Conflict):
    def __init__(self) -> None:
        super().__init__("request_changed")


class RuleChangeNotAcknowledged(Conflict):
    def __init__(self) -> None:
        super().__init__("rules_changed_acknowledge")


class FeeAlreadyRefunded(Conflict):
    def __init__(self) -> None:
        super().__init__("fee_already_refunded")
