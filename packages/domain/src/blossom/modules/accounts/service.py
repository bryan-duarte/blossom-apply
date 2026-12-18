from blossom.core.db.core_schema import Transaction
from blossom.modules.accounts.contract import AccountTransaction, MemberAccount
from blossom.modules.accounts.errors import AccountNotFound
from blossom.modules.accounts.repository import AccountsRepository
from blossom.modules.policies.client import PoliciesClient

LAST_DIGITS = 4
REFUND_MARKER = "fee refund"


def _is_refundable_fee(transaction: Transaction, patterns: list[str]) -> bool:
    description = transaction.description.lower()
    if transaction.amount >= 0 or REFUND_MARKER in description:
        return False
    return any(pattern.lower() in description for pattern in patterns)


class AccountsService:
    def __init__(self, repository: AccountsRepository, policies: PoliciesClient) -> None:
        self._repository = repository
        self._policies = policies

    async def checking(self, member_id: int) -> MemberAccount:
        found = await self._repository.checking(member_id)
        if found is None:
            raise AccountNotFound()
        sub_account, account_number = found
        rule_set = await self._policies.active_rule_set()
        patterns = rule_set.values.refundable_fee_descriptions
        return MemberAccount(
            name=sub_account.name,
            last4=account_number[-LAST_DIGITS:],
            available=sub_account.available,
            transactions=[
                AccountTransaction(
                    id=row.id,
                    date=row.date,
                    description=row.description,
                    amount=row.amount,
                    balance_after=row.balance_after,
                    refundable_fee=_is_refundable_fee(row, patterns),
                )
                for row in await self._repository.transactions(sub_account.id)
            ],
        )
