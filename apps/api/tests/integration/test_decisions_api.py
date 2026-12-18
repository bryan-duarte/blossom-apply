from collections.abc import AsyncIterator
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

from blossom.core.settings import get_demo_settings, get_settings
from blossom.main import create_app
from blossom_testkit.cases import WaitingRequest, seed_request_awaiting_decision
from blossom_testkit.environment import TEST_DATABASES, ContainerEnvironment
from blossom_testkit.ledger import Ledger, Posting

pytestmark = pytest.mark.anyio

ANALYST_HEADERS = {"X-Actor-Role": "luis", "X-Actor-Id": "S14"}
SMALL_FEE = Decimal("35.00")
FEE_DAY = date(2026, 12, 14)
MESSAGE_SENT_AT = datetime(2026, 12, 14, 18, 30, tzinfo=UTC)


def api_environment(containers: ContainerEnvironment) -> dict[str, str]:
    """The app reads its settings from the environment: every outside host is WireMock."""
    return {
        "CORE_DATABASE_URL": containers.role_url("app_rw", TEST_DATABASES.core),
        "OPS_DATABASE_URL": containers.role_url("app_rw", TEST_DATABASES.ops),
        "AGENT_CORE_DATABASE_URL": containers.role_url("agent_ro", TEST_DATABASES.core),
        "AGENT_OPS_DATABASE_URL": containers.role_url("agent_writer", TEST_DATABASES.ops),
        "AGENTS_DATABASE_URL": containers.role_url(
            "app_rw", TEST_DATABASES.agents, driver="postgresql"
        ),
        "CORE_BANKING_URL": containers.lane("core-banking", "ok"),
        "OPENROUTER_BASE_URL": containers.lane("jev", "ok"),
        "OPENROUTER_API_KEY": "",
        "ANTHROPIC_API_KEY": "",
        "AWS_ACCESS_KEY_ID": "",
        "AWS_SECRET_ACCESS_KEY": "",
    }


@pytest.fixture
async def api(
    test_databases: ContainerEnvironment,
    wiremock: ContainerEnvironment,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[httpx.AsyncClient]:
    for name, value in api_environment(test_databases).items():
        monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=transport, base_url="http://api.test") as client,
    ):
        demo = get_demo_settings()
        session = await client.post(
            "/session",
            json={"email": demo.email, "password": demo.password.get_secret_value()},
        )
        client.headers["Authorization"] = f"Bearer {session.json()['token']}"
        yield client
    get_settings.cache_clear()


@pytest.fixture
async def waiting_request(
    core_admin_engine: AsyncEngine, ops_admin_engine: AsyncEngine, member_id: int
) -> WaitingRequest:
    ledger = Ledger(core_admin_engine, member_id)
    checking = await ledger.open_checking()
    fee = await ledger.post(
        checking, Posting(FEE_DAY, "Fee Withdrawal ; Courtesy Pay fee", -SMALL_FEE)
    )
    conversation = await ledger.message(MESSAGE_SENT_AT, chosen_transaction_id=fee)
    return await seed_request_awaiting_decision(
        ops_admin_engine, member_id, conversation, SMALL_FEE, fee
    )


def approval(request: WaitingRequest, **changes: Any) -> dict[str, Any]:
    return {
        "action": "approve",
        "request_id": str(request.request_id),
        "expected_version": request.version,
        "final_reply": request.draft_reply,
        **changes,
    }


async def decide(
    api: httpx.AsyncClient, request: WaitingRequest, body: dict[str, Any], key: str
) -> httpx.Response:
    headers = {**ANALYST_HEADERS, "Idempotency-Key": key}
    return await api.post(f"/cases/{request.case_id}/decision", json=body, headers=headers)


async def test_an_analyst_approval_of_a_small_refund_queues_the_refund(
    api: httpx.AsyncClient, waiting_request: WaitingRequest
) -> None:
    response = await decide(api, waiting_request, approval(waiting_request), str(uuid4()))

    body = response.json()
    assert response.status_code == 200
    assert (body["request_status"], body["case_status"]) == ("approved", "refund_pending")
    assert body["message"] == "Refund approved. The member gets your reply after the refund."


async def test_a_retried_decision_with_the_same_key_returns_the_first_result(
    api: httpx.AsyncClient, waiting_request: WaitingRequest
) -> None:
    key = str(uuid4())
    first = await decide(api, waiting_request, approval(waiting_request), key)

    retried = await decide(api, waiting_request, approval(waiting_request), key)

    assert retried.status_code == 200
    assert retried.json() == first.json()


async def test_a_decision_on_a_view_that_is_out_of_date_is_refused(
    api: httpx.AsyncClient, waiting_request: WaitingRequest
) -> None:
    stale = approval(waiting_request, expected_version=waiting_request.version + 1)

    response = await decide(api, waiting_request, stale, str(uuid4()))

    assert response.status_code == 409
    assert response.json()["code"] == "request_changed"
