import asyncio
from collections.abc import Awaitable


async def with_timeout[T](operation: Awaitable[T], seconds: float) -> T:
    async with asyncio.timeout(seconds):
        return await operation
