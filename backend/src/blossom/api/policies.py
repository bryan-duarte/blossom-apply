from typing import Annotated

from fastapi import APIRouter, Depends, Request

from blossom.api.actor import StaffActor, SupervisorActor
from blossom.api.deps import container_of
from blossom.api.rate_limit import SENSITIVE_RATE, limiter
from blossom.container import Container
from blossom.contracts.policies import RuleSet, RuleSetsView, SaveRuleSet

router = APIRouter(prefix="/policies", tags=["policies"])

AppContainer = Annotated[Container, Depends(container_of)]


@router.get("/rules")
async def get_rules(_: StaffActor, container: AppContainer) -> RuleSetsView:
    return await container.policies.rule_sets()


@router.put("/rules")
@limiter.limit(SENSITIVE_RATE)
async def save_rules(
    request: Request, command: SaveRuleSet, actor: SupervisorActor, container: AppContainer
) -> RuleSet:
    return await container.policies.save_rule_set(actor, command)
