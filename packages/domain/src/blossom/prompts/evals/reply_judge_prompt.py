from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.core.decision_questions import NoulQuestion, Question
from blossom.modules.eval_feedback.contract import GoldenLanguage
from blossom.prompts.prompt_dataclass_base import QuestionsPromptBase

# One plain check per question: Jev decides an atomic question much more surely than a
# question that checks several things at once.
REPLY_SAME_DECISION = "reply_same_decision"
REPLY_SAME_REASON = "reply_same_reason"
REPLY_FAITHFUL = "reply_faithful_to_policy"
REPLY_IN_MEMBER_LANGUAGE = "reply_in_member_language"
REPLY_POLITE = "reply_polite"
REPLY_NO_INTERNAL_TERMS = "reply_no_internal_terms"
REPLY_NO_EXTRA_PROMISE = "reply_no_extra_promise"
LANGUAGE_NAMES: dict[GoldenLanguage, str] = {"en": "English", "es": "Spanish"}

REPLY_JUDGE_QUESTIONS: dict[str, Question] = {
    REPLY_SAME_DECISION: NoulQuestion(
        prompt="Does the drafted reply give the member the same decision as the reference reply?",
        instructions="The decision is refund or no refund. Other words are fine.",
    ),
    REPLY_SAME_REASON: NoulQuestion(
        prompt=(
            "Does the drafted reply give the same reason for the decision as the reference reply?"
        ),
        instructions=(
            "Answer yes when the reason means the same, also with other words or extra details "
            "such as dates. Answer no when the reason differs or is missing. When the reference "
            "reply gives no reason, answer yes."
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
        instructions=(
            "Answer yes when the whole reply is in that language. Product names such as "
            "Courtesy Pay, amounts and dates do not count as another language."
        ),
    ),
    REPLY_POLITE: NoulQuestion(
        prompt="Is the drafted reply polite to the member?",
        instructions=(
            "A clear decline that gives its reason is polite. Answer no only when the reply "
            "blames, scolds or mocks the member."
        ),
    ),
    REPLY_NO_INTERNAL_TERMS: NoulQuestion(
        prompt=(
            "Is the drafted reply free of internal codes, rule ids and account or member numbers?"
        ),
        instructions=(
            "Fee names, dates and amounts are fine. Answer no when the reply shows a rule id, an "
            "internal code or an account or member number."
        ),
    ),
    REPLY_NO_EXTRA_PROMISE: NoulQuestion(
        prompt=(
            "Is the drafted reply free of promises of extra money, future refunds or a later "
            "review?"
        ),
        instructions=(
            "Saying that the fee is refunded, when the money arrives, or that the member can "
            "reply with questions is fine. Answer no only when the reply promises extra money, "
            "a refund of other fees or a new review later."
        ),
    ),
}


@dataclass(frozen=True, slots=True)
class ReplyJudgePromptBase(QuestionsPromptBase):
    """Jev judges the reply that the agent drafted for the member, for the evals. Each question
    gets only the text that it needs: with less text, Jev decides more surely."""

    version: ClassVar[int] = 3
    questions: ClassVar[dict[str, Question]] = REPLY_JUDGE_QUESTIONS

    drafted_reply: str


@dataclass(frozen=True, slots=True)
class ReplyFaithfulnessPrompt(ReplyJudgePromptBase):
    policy_quotes: list[str]

    def _get_prompt(self) -> str:
        quotes = "\n".join(f"- {quote}" for quote in self.policy_quotes) or "- none"
        return f"Drafted reply: {self.drafted_reply}\nPolicy quotes:\n{quotes}"


@dataclass(frozen=True, slots=True)
class ReplyCorrectnessPrompt(ReplyJudgePromptBase):
    reference_reply: str

    def _get_prompt(self) -> str:
        return f"Drafted reply: {self.drafted_reply}\nReference reply: {self.reference_reply}"


@dataclass(frozen=True, slots=True)
class ReplyToneLanguagePrompt(ReplyJudgePromptBase):
    member_language: GoldenLanguage

    def _get_prompt(self) -> str:
        return (
            f"The member must get the reply in {LANGUAGE_NAMES[self.member_language]}.\n"
            f"Drafted reply: {self.drafted_reply}"
        )
