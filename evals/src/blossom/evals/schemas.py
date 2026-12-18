from pydantic import BaseModel, ConfigDict


class InsertedFixture(BaseModel):
    """Where the fixture of one case landed. `transaction_ids` maps a golden ref to its row id."""

    model_config = ConfigDict(frozen=True)

    conversation_id: int
    member_id: int
    transaction_ids: dict[str, int]
