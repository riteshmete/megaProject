"""The shapes of the data sent to and from the API. FastAPI and Pydantic check them for us."""

from typing import Literal

from pydantic import BaseModel, field_validator, model_validator


# ---------- /analyze ----------
# Every field has a default: if the AI forgets a section, the page still gets an empty one.

def to_text(item) -> str:
    """The AI sometimes sends {"name": "Amol", "role": "Tenant"} instead of a sentence."""
    if isinstance(item, dict):
        return " - ".join(str(value) for value in item.values())
    return str(item)


class FromAI(BaseModel):
    """Base for everything the AI sends. A missing or empty (null) field gets its default value."""

    @model_validator(mode="before")
    @classmethod
    def drop_nulls(cls, data):
        if isinstance(data, dict):
            return {key: value for key, value in data.items() if value is not None}
        return data


class RiskWarning(FromAI):
    title: str = ""
    explanation: str = ""
    level: Literal["Low", "Medium", "High"] = "Medium"

    @field_validator("level", mode="before")
    @classmethod
    def clean_level(cls, value):
        # The AI sometimes writes "high" or "Medium risk": keep only the word we know
        for level in ("Low", "Medium", "High"):
            if level.lower() in str(value).lower():
                return level
        return "Medium"


class Clause(FromAI):
    title: str = ""
    original_text: str = ""
    explanation: str = ""


class Fairness(FromAI):
    favored_party: str = "Balanced"
    reasons: list[str] = []

    @field_validator("reasons", mode="before")
    @classmethod
    def to_text_list(cls, value):
        return [to_text(item) for item in value] if isinstance(value, list) else []


class RelatedLaw(FromAI):
    law_id: str = ""        # chosen by the AI from the list in services/laws.py
    clause: str = ""        # which part of the document it relates to
    why: str = ""
    name: str = ""          # filled in by us from the checked list, never by the AI
    url: str = ""


class Analysis(FromAI):
    document_type: str = "Legal document"
    summary: str = ""
    simple_explanation: str = ""
    parties: list[str] = []
    important_dates: list[str] = []
    money: list[str] = []
    key_points: list[str] = []
    warnings: list[RiskWarning] = []
    fairness: Fairness = Fairness()
    clauses: list[Clause] = []
    related_laws: list[RelatedLaw] = []

    # Filled in by us, not by the AI
    document_text: str = ""
    was_cut: bool = False   # True if the document was too long and only the start was read

    @field_validator("parties", "important_dates", "money", "key_points", mode="before")
    @classmethod
    def to_text_list(cls, value):
        return [to_text(item) for item in value] if isinstance(value, list) else []


# ---------- /ask ----------
class Question(BaseModel):
    """What the page sends to /ask."""
    document_text: str
    question: str


class Answer(BaseModel):
    """What /ask sends back."""
    answer: str
