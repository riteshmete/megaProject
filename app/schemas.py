"""The shapes of our data. The AI must fill in Analysis exactly as written here."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

Level = Literal["Low", "Medium", "High"]


class Question(BaseModel):
    """What the page sends to /ask."""
    document_text: str
    question: str


class AIModel(BaseModel):
    # Groq only accepts shapes that don't allow extra fields
    model_config = ConfigDict(extra="forbid")


class Clause(AIModel):
    clause: str
    original_text: str
    simple_explanation: str
    importance: Level


class AttentionArea(AIModel):
    title: str
    description: str
    severity: Level


class PartyScore(AIModel):
    party: str
    score: int


class SupportingClause(AIModel):
    clause: str
    target_party: str
    explanation: str


class Favorability(AIModel):
    favored_party: str
    party_scores: list[PartyScore]
    confidence: Level
    verdict: str
    overall_assessment: str
    reasons: list[str]
    supporting_clauses: list[SupportingClause]


class Analysis(AIModel):
    """The explanation of a document, as shown on the page."""
    document_language: str
    document_type: str
    summary: str
    simple_explanation: str
    parties: list[str]
    important_dates: list[str]
    financial_obligations: list[str]
    key_points: list[str]
    rights: list[str]
    responsibilities: list[str]
    termination_conditions: list[str]
    important_clauses: list[Clause]
    attention_areas: list[AttentionArea]
    overall_attention_level: Level
    favorability_analysis: Favorability
