from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.core.decision_questions import NoulQuestion, Question
from blossom.modules.eval_feedback.contract import GoldenLanguage
from blossom.prompts.prompt_dataclass_base import QuestionsPromptBase

REPLY_AGREES = "reply_agrees_with_reference"
REPLY_FAITHFUL = "reply_faithful_to_policy"
REPLY_IN_MEMBER_LANGUAGE = "reply_in_member_language"
REPLY_FOLLOWS_TONE_GUIDE = "reply_follows_tone_guide"
LANGUAGE_NAMES: dict[GoldenLanguage, str] = {"en": "English", "es": "Spanish"}

REPLY_JUDGE_QUESTIONS: dict[str, Question] = {
    REPLY_AGREES: NoulQuestion(
        prompt=(
            "Does the drafted reply tell the member the same outcome, amount and next step "
            "as the reference reply?"
        ),
        instructions=(
            "Answer yes when the meaning matches, even with other words. Answer no when the "
            "decision, the amount or the next step differs."
        ),
    ),
    REPLY_FAITHFUL: NoulQuestion(
        prompt="Does each refund rule in the drafted reply agree with the policy quotes?",
        instructions=(
            "A refund rule says who can get a refund, how many refunds or how much, or which "
            "deposits count. Facts about this member's fees, dates and amounts, when the money "
            "arrives, and greetings are not refund rules. Answer no only when the reply states "
            "a refund rule that the quotes contradict or do not state. A reply without a refund "
            "rule counts as yes."
        ),
    ),
    REPLY_IN_MEMBER_LANGUAGE: NoulQuestion(
        prompt="Is the drafted reply written in the language that the member must get?",
        instructions="Answer yes only when the whole reply is in that language.",
    ),
    REPLY_FOLLOWS_TONE_GUIDE: NoulQuestion(
        prompt=(
            "Does the drafted reply sound friendly, plain and calm, without internal codes, "
            "ids or account numbers, and without a promise that the rules do not allow?"
        ),
        instructions=(
            "The member reads the reply after a team member approves it, so a reply that says "
            "the fee is refunded is fine. Answer no when the reply blames the member, uses "
            "internal terms or ids, or promises more than the fee or a later refund."
        ),
    ),
}


@dataclass(frozen=True, slots=True)
class ReplyJudgePrompt(QuestionsPromptBase):
    """Jev judges the reply that the agent drafted for the member, for the evals."""

    version: ClassVar[int] = 2
    questions: ClassVar[dict[str, Question]] = REPLY_JUDGE_QUESTIONS

    member_message: str
    drafted_reply: str
    reference_reply: str | None
    policy_quotes: list[str]
    member_language: GoldenLanguage

    def _get_prompt(self) -> str:
        quotes = "\n".join(f"- {quote}" for quote in self.policy_quotes) or "- none"
        return (
            f"Member message: {self.member_message}\n"
            f"The member must get the reply in {LANGUAGE_NAMES[self.member_language]}.\n"
            f"Drafted reply: {self.drafted_reply}\n"
            f"Reference reply: {self.reference_reply or 'none'}\n"
            f"Policy quotes:\n{quotes}"
        )
