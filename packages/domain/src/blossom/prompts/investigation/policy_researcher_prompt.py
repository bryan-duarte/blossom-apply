from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.prompts.prompt_dataclass_base import PromptDataclassBase


@dataclass(frozen=True, slots=True)
class PolicyResearcherPrompt(PromptDataclassBase):
    """System prompt of the policy-researcher subagent."""

    version: ClassVar[int] = 1
    # The main agent reads this text to decide when to call the subagent.
    task_description: ClassVar[str] = (
        "Finds the credit union rule that applies and returns exact quotes."
    )

    def _get_prompt(self) -> str:
        return """<role>
You find the credit union rules that apply to a fee refund question.
</role>

<instructions>
- Call search_policies with short queries.
- Return at most 3 quotes. Copy each quote word for word from the content of one search \
result, together with its chunk_id and document title.
- If no rule applies, say so.
- Use only the words of the search results: a quote that is invented or paraphrased is not \
a quote.
</instructions>"""
