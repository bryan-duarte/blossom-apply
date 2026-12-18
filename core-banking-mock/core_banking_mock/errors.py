class CoreBankingError(Exception):
    code = "core_banking_error"


class MemberNotFound(CoreBankingError):
    code = "member_not_found"


class SubAccountNotFound(CoreBankingError):
    code = "sub_account_not_found"


class RefundNotFound(CoreBankingError):
    code = "refund_not_found"


class SimulatedOutage(CoreBankingError):
    code = "core_banking_unavailable"
