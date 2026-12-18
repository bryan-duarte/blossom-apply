from typing import Protocol


# Inbound: the use cases the API may call. The container exposes the module as this type.
class IntakeCommands(Protocol):
    async def process(self, conversation_id: int) -> None: ...

    async def process_waiting(self) -> None: ...
