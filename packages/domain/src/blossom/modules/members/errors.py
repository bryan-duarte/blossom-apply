from blossom.core.errors import TransientDependencyError


class MemberNotFound(Exception):
    pass


class CoreBankingUnavailable(TransientDependencyError):
    pass
