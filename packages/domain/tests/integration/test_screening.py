from decimal import Decimal

import httpx
import pytest

from blossom.core.typed_decisions import TypedDecisionsClient
from blossom.modules.guardrails.contract import GuardrailVerdict
from blossom.modules.screening.contract import RiskLevel, ScreeningResult, Topic
from blossom.modules.screening.service import ScreeningService
from blossom_testkit.environment import ContainerEnvironment

pytestmark = pytest.mark.anyio

JEV = "jev"
JEV_MODEL = "typesafe/jev-1.16"
TEST_API_KEY = "test-jev-key"
TIMEOUT_S = 5.0
CHECKED_MESSAGE = GuardrailVerdict(
    status="checked",
    masked_text="I was charged a $35 Courtesy Pay fee, but my paycheck came in that same day.",
)


async def screen(wiremock: ContainerEnvironment, scenario: str) -> ScreeningResult:
    async with httpx.AsyncClient(base_url=wiremock.lane(JEV, scenario)) as http:
        typed_decisions = TypedDecisionsClient(http, TEST_API_KEY, JEV_MODEL, TIMEOUT_S)
        return await ScreeningService(typed_decisions).screen(CHECKED_MESSAGE)


async def test_a_calm_fee_refund_request_is_low_risk(wiremock: ContainerEnvironment) -> None:
    result = await screen(wiremock, "ok")

    assert result.topic is Topic.FEE_REFUND
    assert result.language == "en"
    assert result.risk_level is RiskLevel.LOW
    assert result.reasons == []
    assert result.cost_usd == Decimal("0.00042")


async def test_a_threat_makes_the_message_high_risk(wiremock: ContainerEnvironment) -> None:
    result = await screen(wiremock, "threat")

    assert result.risk_level is RiskLevel.HIGH
    assert [(reason.rule_id, reason.reason_code) for reason in result.reasons] == [
        ("S03", "threat_or_coercion"),
    ]


async def test_a_signal_that_jev_did_not_answer_counts_as_unsafe(
    wiremock: ContainerEnvironment,
) -> None:
    result = await screen(wiremock, "partial")

    assert result.risk_level is RiskLevel.HIGH
    assert [reason.rule_id for reason in result.reasons] == ["S02", "S03", "S04", "S05", "S06"]


@pytest.mark.parametrize(
    "scenario",
    [
        pytest.param("server-error", id="server error"),
        pytest.param("malformed", id="body of the wrong shape"),
        pytest.param("connection-reset", id="dropped connection"),
    ],
)
async def test_a_jev_outage_sends_the_message_to_review(
    wiremock: ContainerEnvironment, scenario: str
) -> None:
    result = await screen(wiremock, scenario)

    assert result.risk_level is RiskLevel.REVIEW
    assert [(reason.rule_id, reason.reason_code) for reason in result.reasons] == [
        ("S00", "screening_unavailable"),
    ]
    assert result.topic is None
