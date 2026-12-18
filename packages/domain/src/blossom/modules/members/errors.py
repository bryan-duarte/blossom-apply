from blossom.core.errors import RejectedByDependency, TransientDependencyError


class MemberNotFound(Exception):
    pass


class CoreBankingUnavailable(TransientDependencyError):
    pass


class CoreBankingRejected(RejectedByDependency):
    pass
