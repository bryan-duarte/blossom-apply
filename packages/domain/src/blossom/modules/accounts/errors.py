from blossom.core.errors import NotFound


class AccountNotFound(NotFound):
    def __init__(self) -> None:
        super().__init__("account_not_found")
