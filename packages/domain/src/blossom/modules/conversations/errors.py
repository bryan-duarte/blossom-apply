from blossom.core.errors import InvalidInput, NotFound


class ConversationNotFound(NotFound):
    def __init__(self) -> None:
        super().__init__("conversation_not_found")


class NotARefundableFee(InvalidInput):
    def __init__(self) -> None:
        super().__init__("not_a_refundable_fee")


class TransactionNotFound(NotFound):
    def __init__(self) -> None:
        super().__init__("transaction_not_found")
