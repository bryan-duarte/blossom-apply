from datetime import date
from decimal import Decimal
from uuid import UUID

import httpx
import pytest

from blossom.modules.members.contract import RefundCommand
from blossom.modules.members.core_banking import CoreBankingClient
from blossom.modules.members.errors import (
    CoreBankingRejected,
    CoreBankingUnavailable,
    MemberNotFound,
)
from blossom_testkit.environment import ContainerEnvironment

pytestmark = pytest.mark.anyio

CORE_BANKING = "core-banking"
TIMEOUT_S = 5.0
REFUND = RefundCommand(
    idem_key=UUID("00000000-0000-4000-8000-0000000000aa"),
    sub_account_id=10,
    amount=Decimal("35.00"),
    description="Courtesy Pay fee refund",
)


async def test_a_member_profile_carries_the_standing_the_rules_read(
    wiremock: ContainerEnvironment, member_id: int
) -> None:
    async with httpx.AsyncClient(
        base_url=wiremock.lane(CORE_BANKING, "ok"), timeout=TIMEOUT_S
    ) as http:
        profile = await CoreBankingClient(http).profile(member_id)

    assert profile.member_id == member_id
    assert profile.member_since == date(2019, 4, 2)
    assert (profile.unpaid_debts, profile.fraud_flag) == (Decimal("0.00"), False)


async def test_a_flagged_member_profile_shows_the_fraud_flag_and_the_debts(
    wiremock: ContainerEnvironment, member_id: int
) -> None:
    async with httpx.AsyncClient(
        base_url=wiremock.lane(CORE_BANKING, "flagged"), timeout=TIMEOUT_S
    ) as http:
        profile = await CoreBankingClient(http).profile(member_id)

    assert (profile.unpaid_debts, profile.fraud_flag) == (Decimal("42.50"), True)


@pytest.mark.parametrize(
    ("scenario", "error"),
    [
        pytest.param("not-found", MemberNotFound, id="unknown member"),
        pytest.param("server-error", CoreBankingUnavailable, id="server error"),
        pytest.param("malformed", CoreBankingUnavailable, id="body of the wrong shape"),
        pytest.param("connection-reset", CoreBankingUnavailable, id="dropped connection"),
    ],
)
async def test_a_profile_that_core_banking_cannot_give_raises_a_clear_error(
    wiremock: ContainerEnvironment, member_id: int, scenario: str, error: type[Exception]
) -> None:
    async with httpx.AsyncClient(
        base_url=wiremock.lane(CORE_BANKING, scenario), timeout=TIMEOUT_S
    ) as http:
        with pytest.raises(error):
            await CoreBankingClient(http).profile(member_id)


@pytest.mark.parametrize(
    ("scenario", "error"),
    [
        pytest.param("refused", CoreBankingRejected, id="refused, do not retry"),
        pytest.param("server-error", CoreBankingUnavailable, id="server error, retry later"),
        pytest.param("connection-reset", CoreBankingUnavailable, id="dropped, retry later"),
    ],
)
async def test_a_failed_refund_tells_a_refusal_from_an_outage(
    wiremock: ContainerEnvironment, scenario: str, error: type[Exception]
) -> None:
    async with httpx.AsyncClient(
        base_url=wiremock.lane(CORE_BANKING, scenario), timeout=TIMEOUT_S
    ) as http:
        with pytest.raises(error):
            await CoreBankingClient(http).execute_refund(REFUND)
