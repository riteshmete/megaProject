"""The shapes of the data sent to and from the API. FastAPI checks them for us."""

from pydantic import BaseModel


class Question(BaseModel):
    """What the page sends to /ask."""
    document_text: str
    question: str


class Answer(BaseModel):
    """What /ask sends back."""
    answer: str
