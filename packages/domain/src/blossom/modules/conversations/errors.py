from blossom.core.errors import NotFound


class ConversationNotFound(NotFound):
    def __init__(self) -> None:
        super().__init__("conversation_not_found")


class TransactionNotFound(NotFound):
    def __init__(self) -> None:
        super().__init__("transaction_not_found")
