from abc import ABC, abstractmethod
from datetime import date
from typing import ClassVar

from pydantic.dataclasses import dataclass as pydantic_dataclass

from blossom.core.decision_questions import Question

MONTH_NAMES = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def readable_date(day: date) -> str:
    """Day, month name and year only, for example "18 December 2026"."""
    return f"{day.day} {MONTH_NAMES[day.month - 1]} {day.year}"


@pydantic_dataclass(frozen=True, slots=True)
class PromptDataclassBase(ABC):
    """One prompt. Its typed fields are the values that the prompt text needs.

    Raise `version` each time the text changes, so a run shows which instructions it got.
    """

    version: ClassVar[int]

    @property
    def prompt_str(self) -> str:
        return self._get_prompt()

    @abstractmethod
    def _get_prompt(self) -> str:
        raise NotImplementedError


@pydantic_dataclass(frozen=True, slots=True)
class QuestionsPromptBase(PromptDataclassBase):
    """A Jev prompt: the text to judge (`prompt_str`) and the typed questions about it."""

    questions: ClassVar[dict[str, Question]]
