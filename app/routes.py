"""The API endpoints. They only check the input and call the services, which do the real work."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile

from app.rate_limit import analyze_limit, ask_limit

from app.schemas import Analysis, Answer, Question
from app.services.ai import answer_question, explain_document
from app.services.pdf_reader import CUT_NOTE, MAX_TEXT_CHARS, InvalidInputError, read_text, validate_pdf

router = APIRouter()

MAX_QUESTION_CHARS = 1000


# These are plain "def" (not "async def"), so FastAPI runs them on a worker thread
# and the server can answer other users while waiting for the AI.
@router.post("/analyze", dependencies=[Depends(analyze_limit)])
def analyze(file: Annotated[UploadFile, File()]) -> Analysis:
    data = file.file.read()

    validate_pdf(file.filename, file.content_type, data)
    text, was_cut = read_text(data)
    analysis = explain_document(text)

    # Send the text back too: the page keeps it and sends it with each question.
    # This way the server doesn't need to remember anything between requests.
    analysis.document_text = text
    analysis.was_cut = was_cut
    return analysis


@router.post("/ask", dependencies=[Depends(ask_limit)])
def ask(body: Question) -> Answer:
    question = body.question.strip()
    if not question:
        raise InvalidInputError("Please type a question.")
    if len(question) > MAX_QUESTION_CHARS:
        raise InvalidInputError(f"Please keep your question under {MAX_QUESTION_CHARS} characters.")
    if not body.document_text.strip():
        raise InvalidInputError("Please analyze a document first.")
    if len(body.document_text) > MAX_TEXT_CHARS + len(CUT_NOTE):
        raise InvalidInputError("The document text is too long.")

    return Answer(answer=answer_question(body.document_text, question))
