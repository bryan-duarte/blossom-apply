from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

from blossom.modules.ai_usage.catalog import model_info

TOKENS_PER_PRICE_UNIT = Decimal(1_000_000)
UNITS_PER_PRICE_UNIT = Decimal(1_000)
COST_SCALE = Decimal("0.000001")


@dataclass(frozen=True)
class TokenCounts:
    uncached_input: int
    cache_read: int
    cache_write: int
    output: int

    @property
    def prompt(self) -> int:
        return self.uncached_input + self.cache_read + self.cache_write


def price_call(model: str, tokens: TokenCounts) -> Decimal | None:
    info = model_info(model)
    if info is None or info.prices is None:
        return None
    is_long_prompt = (
        info.long_prompt_threshold is not None
        and info.long_prompt_prices is not None
        and tokens.prompt > info.long_prompt_threshold
    )
    prices = info.long_prompt_prices if is_long_prompt and info.long_prompt_prices else info.prices
    total = (
        tokens.uncached_input * prices.input
        + tokens.cache_write * prices.cache_write_5m
        + tokens.cache_read * prices.cache_read
        + tokens.output * prices.output
    ) / TOKENS_PER_PRICE_UNIT
    return total.quantize(COST_SCALE)


def price_units(model: str, billed_units: Mapping[str, int]) -> Decimal | None:
    info = model_info(model)
    if info is None or not info.prices_per_thousand_units:
        return None
    paid_units = {key: count for key, count in billed_units.items() if count > 0}
    has_unpriced_units = any(key not in info.prices_per_thousand_units for key in paid_units)
    if has_unpriced_units:
        return None
    total = sum(
        (count * info.prices_per_thousand_units[key] for key, count in paid_units.items()),
        Decimal(0),
    )
    return (total / UNITS_PER_PRICE_UNIT).quantize(COST_SCALE)
