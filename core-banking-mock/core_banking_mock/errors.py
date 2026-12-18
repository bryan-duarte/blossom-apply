class CoreBankingError(Exception):
    code = "core_banking_error"


class MemberNotFound(CoreBankingError):
    code = "member_not_found"
