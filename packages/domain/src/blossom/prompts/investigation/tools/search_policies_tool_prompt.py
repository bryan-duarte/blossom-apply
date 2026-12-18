from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.prompts.prompt_dataclass_base import PromptDataclassBase


@dataclass(frozen=True, slots=True)
class SearchPoliciesToolPrompt(PromptDataclassBase):
    """The search_policies tool description. The model reads it to pick the tool."""

    version: ClassVar[int] = 1

    def _get_prompt(self) -> str:
        return (
            "Search the credit union policy documents with a short query, for example 'same day "
            "deposit fee refund'. Each result has chunk_id, document_title, heading, content and "
            "a relevance score. Copy quotes word for word from content, and give the chunk_id of "
            "the result with each quote. top sets the number of results, from 1 to 8."
        )
