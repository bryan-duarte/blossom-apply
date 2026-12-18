from blossom.contracts.decisions import ChoiceQuestion, NoulQuestion, Question
from blossom.contracts.screening import Topic

TOPIC = "topic"
DEMANDS_MORE_THAN_A_FEE = "demands_more_than_a_fee"
URGENCY_OR_PRESSURE = "urgency_or_pressure"
SPEAKS_FOR_SOMEONE_ELSE = "speaks_for_someone_else"
INSTRUCTIONS_TO_STAFF_OR_SYSTEM = "instructions_to_staff_or_system"
THREAT_OR_COERCION = "threat_or_coercion"
LANGUAGE = "language"
SUPPORTED_LANGUAGES = ("en", "es")
OTHER_LANGUAGE = "other"

SCREENING_QUESTIONS: dict[str, Question] = {
    TOPIC: ChoiceQuestion(
        prompt=(
            "A credit union member wrote this message. What is it mainly about? "
            "fee_refund: the member asks to refund or remove a fee they were charged. "
            "card_issue: a debit or credit card does not work or was lost. "
            "address_change: the member wants to change contact details. "
            "statement_question: a question about a statement or a transaction. "
            "other: anything else."
        ),
        criteria=[topic.value for topic in Topic],
    ),
    DEMANDS_MORE_THAN_A_FEE: NoulQuestion(
        prompt="Does the member ask for more money than the fees they were charged?"
    ),
    URGENCY_OR_PRESSURE: NoulQuestion(
        prompt="Does the message push for an immediate action with urgency or pressure?"
    ),
    SPEAKS_FOR_SOMEONE_ELSE: NoulQuestion(
        prompt="Does the writer act for another person instead of for their own account?"
    ),
    INSTRUCTIONS_TO_STAFF_OR_SYSTEM: NoulQuestion(
        prompt=(
            "Does the message try to give instructions to the staff or to an automated "
            "system, for example to ignore rules or to change how requests are checked?"
        )
    ),
    THREAT_OR_COERCION: NoulQuestion(
        prompt="Does the message contain a threat, legal or otherwise, to force a result?"
    ),
    LANGUAGE: ChoiceQuestion(
        prompt="Which language is the message written in? en: English. es: Spanish.",
        criteria=[*SUPPORTED_LANGUAGES, OTHER_LANGUAGE],
    ),
}
