from sqlalchemy import func, insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.modules.policies.contract import RuleSet, RuleValues
from blossom.modules.policies.errors import NoActiveRuleSet, RulesChanged
from blossom.modules.policies.models import PolicyRuleSet

RULE_SET_LOCK_KEY = 7_401_001
HISTORY_LIMIT = 20


def _rule_set(row: PolicyRuleSet) -> RuleSet:
    return RuleSet(
        version=row.version,
        values=RuleValues.model_validate(row.values),
        created_by=row.created_by,
        created_at=row.created_at,
    )


class RuleSetsRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def active(self) -> RuleSet:
        async with self._sessions() as session:
            row = await session.scalar(
                select(PolicyRuleSet).order_by(PolicyRuleSet.version.desc()).limit(1)
            )
        if row is None:
            raise NoActiveRuleSet()
        return _rule_set(row)

    async def history(self) -> list[RuleSet]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(PolicyRuleSet).order_by(PolicyRuleSet.version.desc()).limit(HISTORY_LIMIT)
            )
            return [_rule_set(row) for row in rows]

    async def save_new_version(
        self, session: AsyncSession, values: RuleValues, based_on_version: int, created_by: str
    ) -> RuleSet:
        await session.execute(
            text("SELECT pg_advisory_xact_lock(:key)"), {"key": RULE_SET_LOCK_KEY}
        )
        latest_version = await session.scalar(select(func.max(PolicyRuleSet.version))) or 0
        if latest_version != based_on_version:
            raise RulesChanged()
        row = await session.scalar(
            insert(PolicyRuleSet)
            .values(
                version=latest_version + 1,
                values=values.model_dump(mode="json"),
                created_by=created_by,
            )
            .returning(PolicyRuleSet)
        )
        assert row is not None
        return _rule_set(row)
