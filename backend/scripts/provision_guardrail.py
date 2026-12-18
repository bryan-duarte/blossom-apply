"""Create and version the Bedrock guardrail. Prints the values for .env."""

from typing import Any

import boto3

from blossom.core.settings import BedrockSettings

GUARDRAIL_NAME = "blossom-member-messages"
CROSS_REGION_PROFILE = "us.guardrail.v1:0"
ANONYMIZED_ENTITIES = (
    "NAME",
    "EMAIL",
    "PHONE",
    "ADDRESS",
    "CREDIT_DEBIT_CARD_NUMBER",
    "US_BANK_ACCOUNT_NUMBER",
    "US_SOCIAL_SECURITY_NUMBER",
    "PIN",
    "PASSWORD",
)
BLOCKED_MESSAGE = "We could not process this message."


def guardrail_request() -> dict[str, Any]:
    return {
        "name": GUARDRAIL_NAME,
        "description": "Detects prompt attacks and masks personal data in member messages.",
        "contentPolicyConfig": {
            "filtersConfig": [
                {
                    "type": "PROMPT_ATTACK",
                    "inputStrength": "HIGH",
                    "outputStrength": "NONE",
                    "inputAction": "NONE",
                    "inputEnabled": True,
                    "outputEnabled": False,
                }
            ],
            "tierConfig": {"tierName": "STANDARD"},
        },
        "sensitiveInformationPolicyConfig": {
            "piiEntitiesConfig": [
                {"type": entity, "action": "ANONYMIZE", "inputAction": "ANONYMIZE"}
                for entity in ANONYMIZED_ENTITIES
            ]
        },
        "crossRegionConfig": {"guardrailProfileIdentifier": CROSS_REGION_PROFILE},
        "blockedInputMessaging": BLOCKED_MESSAGE,
        "blockedOutputsMessaging": BLOCKED_MESSAGE,
    }


def main() -> None:
    settings = BedrockSettings()
    bedrock = boto3.client(
        "bedrock",
        region_name=settings.region,
        aws_access_key_id=settings.access_key_id.get_secret_value()
        if settings.access_key_id
        else None,
        aws_secret_access_key=settings.secret_access_key.get_secret_value()
        if settings.secret_access_key
        else None,
    )
    guardrail = bedrock.create_guardrail(**guardrail_request())
    version = bedrock.create_guardrail_version(guardrailIdentifier=guardrail["guardrailId"])
    print(f"BEDROCK_GUARDRAIL_ID={guardrail['guardrailId']}")
    print(f"BEDROCK_GUARDRAIL_VERSION={version['version']}")


if __name__ == "__main__":
    main()
