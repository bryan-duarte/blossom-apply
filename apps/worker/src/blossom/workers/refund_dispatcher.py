import asyncio
import contextlib
import signal

from blossom.container import build_container
from blossom.core.logging import configure_logging, get_logger
from blossom.core.settings import get_settings
from blossom.modules.refunds.dispatcher import RefundDispatcher
from blossom.modules.refunds.repository import RefundsRepository

CYCLE_INTERVAL_S = 2

logger = get_logger(__name__)


async def run_until_stopped(dispatcher: RefundDispatcher, stop: asyncio.Event) -> None:
    try:
        await dispatcher.reconcile()
    except Exception:
        logger.exception("refund_reconcile_failed")
    while not stop.is_set():
        try:
            await dispatcher.cycle()
        except Exception:
            logger.exception("refund_cycle_failed")
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), CYCLE_INTERVAL_S)


async def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    container = await build_container(settings)
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for stop_signal in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(stop_signal, stop.set)
    dispatcher = RefundDispatcher(
        RefundsRepository(container.ops_sessions),
        container.ops_unit_of_work,
        container.members,
        container.cases,
        container.conversations,
        container.audit,
    )
    logger.info("refund_worker_started")
    try:
        await run_until_stopped(dispatcher, stop)
    finally:
        await container.close()
        logger.info("refund_worker_stopped")


if __name__ == "__main__":
    asyncio.run(main())
