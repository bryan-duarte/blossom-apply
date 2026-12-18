from uuid import UUID

import httpx
from pydantic import BaseModel, ValidationError

from blossom.modules.members.contract import MemberProfile, RefundCommand, RefundReceipt
from blossom.modules.members.errors import (
    CoreBankingRejected,
    CoreBankingUnavailable,
    MemberNotFound,
)

HTTP_NOT_FOUND = 404


class CoreBankingClient:
    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http

    async def profile(self, member_id: int) -> MemberProfile:
        response = await self._get(f"/members/{member_id}/profile")
        if response.status_code == HTTP_NOT_FOUND:
            raise MemberNotFound()
        return self._parse(response, MemberProfile)

    async def execute_refund(self, command: RefundCommand) -> RefundReceipt:
        try:
            response = await self._http.post(
                "/refunds",
                content=command.model_dump_json(),
                headers={"Content-Type": "application/json"},
            )
        except httpx.HTTPError as exc:
            raise CoreBankingUnavailable(type(exc).__name__) from exc
        return self._parse(response, RefundReceipt)

    async def find_refund(self, idem_key: UUID) -> RefundReceipt | None:
        response = await self._get(f"/refunds/{idem_key}")
        if response.status_code == HTTP_NOT_FOUND:
            return None
        return self._parse(response, RefundReceipt)

    async def _get(self, path: str) -> httpx.Response:
        try:
            return await self._http.get(path)
        except httpx.HTTPError as exc:
            raise CoreBankingUnavailable(type(exc).__name__) from exc

    @staticmethod
    def _parse[Model: BaseModel](response: httpx.Response, model: type[Model]) -> Model:
        if response.is_client_error:
            raise CoreBankingRejected(f"status_{response.status_code}")
        if not response.is_success:
            raise CoreBankingUnavailable(f"status_{response.status_code}")
        try:
            return model.model_validate_json(response.content)
        except ValidationError as exc:
            raise CoreBankingUnavailable("unexpected_response") from exc
