"""The API endpoints. They check the input and call the services, which do the real work."""

from typing import Annotated

from fastapi import APIRouter, File, UploadFile

from app.schemas import Question
from app.services.ai import answer_question, explain_document
from app.services.pdf_reader import MAX_PDF_BYTES, InvalidInputError, cut_text, read_text, validate_pdf

router = APIRouter()

MAX_QUESTION_CHARS = 1000


# These are plain "def" (not "async def"), so FastAPI runs them on a worker thread
# and the server can help other users while waiting for the AI.
@router.post("/analyze")
def analyze(file: Annotated[UploadFile, File()]):
    # Read one byte more than allowed: enough to notice that a file is too large
    data = file.file.read(MAX_PDF_BYTES + 1)
    validate_pdf(file.filename, data)
    text, was_cut = cut_text(read_text(data))

    result = explain_document(text).model_dump()

    # Send the text back too: the page keeps it and sends it with each question,
    # so the server doesn't have to remember anyone's document.
    result["document_text"] = text
    result["was_cut"] = was_cut
    return result


@router.post("/ask")
def ask(body: Question):
    question = body.question.strip()
    if not question:
        raise InvalidInputError("Please type a question.")
    if len(question) > MAX_QUESTION_CHARS:
        raise InvalidInputError(f"Please keep your question under {MAX_QUESTION_CHARS} characters.")

    text, _ = cut_text(body.document_text.strip())
    if not text:
        raise InvalidInputError("Please analyze a document first.")

    return {"answer": answer_question(text, question)}
