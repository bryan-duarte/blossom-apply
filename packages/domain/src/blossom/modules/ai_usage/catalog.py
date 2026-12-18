from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal

from blossom.modules.ai_usage.contract import AiProvider

GUARDRAIL_MODEL = "bedrock-guardrail"
TITAN_EMBEDDINGS_V2 = "amazon.titan-embed-text-v2:0"
HAIKU_LONG_PROMPT_TOKENS = 100_000


@dataclass(frozen=True)
class TokenPrices:
    """Dollars per million tokens."""

    input: Decimal
    cache_write_5m: Decimal
    cache_write_1h: Decimal
    cache_read: Decimal
    output: Decimal


@dataclass(frozen=True)
class AiModel:
    provider: AiProvider
    model: str
    label: str
    role: str
    prices: TokenPrices | None = None
    long_prompt_threshold: int | None = None
    long_prompt_prices: TokenPrices | None = None
    prices_per_thousand_units: Mapping[str, Decimal] = field(default_factory=dict)


HAIKU_5_5 = TokenPrices(
    input=Decimal("0.10"),
    cache_write_5m=Decimal("0.125"),
    cache_write_1h=Decimal("0.20"),
    cache_read=Decimal("0.01"),
    output=Decimal("0.50"),
)
HAIKU_5_5_LONG_PROMPT = TokenPrices(
    input=Decimal("0.50"),
    cache_write_5m=Decimal("0.625"),
    cache_write_1h=Decimal("1"),
    cache_read=Decimal("0.05"),
    output=Decimal("2.50"),
)
SONNET_5_5 = TokenPrices(
    input=Decimal("2"),
    cache_write_5m=Decimal("2.50"),
    cache_write_1h=Decimal("4"),
    cache_read=Decimal("0.10"),
    output=Decimal("10"),
)
# From the AWS Bedrock pricing page, 2026-12-18.
GUARDRAIL_UNIT_PRICES = {
    "contentPolicyUnits": Decimal("0.15"),
    "topicPolicyUnits": Decimal("0.15"),
    "sensitiveInformationPolicyUnits": Decimal("0.10"),
    "contextualGroundingPolicyUnits": Decimal("0.10"),
    "wordPolicyUnits": Decimal(0),
    "sensitiveInformationPolicyFreeUnits": Decimal(0),
}

CATALOG: dict[str, AiModel] = {
    model.model: model
    for model in (
        AiModel(
            provider=AiProvider.ANTHROPIC,
            model="claude-haiku-5-5",
            label="Claude Haiku 5.5",
            role="Investigates the case and drafts the reply",
            prices=HAIKU_5_5,
            long_prompt_threshold=HAIKU_LONG_PROMPT_TOKENS,
            long_prompt_prices=HAIKU_5_5_LONG_PROMPT,
        ),
        AiModel(
            provider=AiProvider.ANTHROPIC,
            model="claude-sonnet-5-5",
            label="Claude Sonnet 5.5",
            role="Takes over when Haiku is not available",
            prices=SONNET_5_5,
        ),
        AiModel(
            provider=AiProvider.OPENROUTER,
            model="typesafe/jev-1.16",
            label="Jev 1.16",
            role="Sorts the message and checks the evidence with fast yes/no answers",
        ),
        AiModel(
            provider=AiProvider.AWS_BEDROCK,
            model=TITAN_EMBEDDINGS_V2,
            label="Amazon Titan Embeddings v2",
            role="Turns the policy question into a search vector",
        ),
        AiModel(
            provider=AiProvider.AWS_BEDROCK,
            model=GUARDRAIL_MODEL,
            label="AWS Bedrock Guardrails",
            role="Hides personal data and blocks attacks on the assistant",
            prices_per_thousand_units=GUARDRAIL_UNIT_PRICES,
        ),
    )
}


def model_info(model: str) -> AiModel | None:
    exact = CATALOG.get(model)
    if exact is not None:
        return exact
    versioned_matches = [info for key, info in CATALOG.items() if model.startswith(f"{key}-")]
    return max(versioned_matches, key=lambda info: len(info.model), default=None)
