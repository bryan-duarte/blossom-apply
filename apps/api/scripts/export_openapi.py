"""Print the API's OpenAPI schema. packages/api-client generates its TypeScript types from it."""

import json
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[3] / ".env.example")

from blossom.main import create_app  # noqa: E402

print(json.dumps(create_app().openapi(), indent=2))
