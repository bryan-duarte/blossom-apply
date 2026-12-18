from blossom.clients.audit import AuditClient
from blossom.contracts.actor import Actor
from blossom.contracts.audit import AuditEntry
from blossom.contracts.policies import RuleSet, RuleSetsView, SaveRuleSet
from blossom.core.db.engines import UnitOfWork
from blossom.modules.policies.rule_sets import RuleSetsRepository


class PoliciesService:
    def __init__(
        self, unit_of_work: UnitOfWork, rule_sets: RuleSetsRepository, audit: AuditClient
    ) -> None:
        self._unit_of_work = unit_of_work
        self._rule_sets = rule_sets
        self._audit = audit

    async def active_rule_set(self) -> RuleSet:
        return await self._rule_sets.active()

    async def rule_sets(self) -> RuleSetsView:
        history = await self._rule_sets.history()
        return RuleSetsView(active=await self._rule_sets.active(), history=history)

    async def save_rule_set(self, actor: Actor, command: SaveRuleSet) -> RuleSet:
        async with self._unit_of_work.transaction() as session:
            saved = await self._rule_sets.save_new_version(
                session, command.values, command.based_on_version, actor.id
            )
            await self._audit.record(
                session,
                AuditEntry(
                    actor=actor,
                    action="rules.saved",
                    entity_type="rule_set",
                    entity_id=str(saved.version),
                    data={"based_on_version": command.based_on_version},
                ),
            )
        return saved
