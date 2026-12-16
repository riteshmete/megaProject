"""Checks the uploaded PDF and reads the text out of it."""

import pymupdf

MAX_PDF_BYTES = 10 * 1024 * 1024   # 10 MB

# Groq's free plan accepts about 8,000 tokens per minute, and a larger request is refused.
# 24,000 bytes is about 5,000 tokens (8-10 pages), which leaves room for the answer.
# We count bytes, not characters, because Hindi and Marathi letters use more tokens.
MAX_TEXT_BYTES = 24_000


class InvalidInputError(Exception):
    """Raised when the user sent something we can't use. The message is shown to the user."""


def validate_pdf(filename: str | None, data: bytes) -> None:
    if not data:
        raise InvalidInputError("This file is empty. Please choose a PDF file.")

    if len(data) > MAX_PDF_BYTES:
        raise InvalidInputError("The PDF is too large. Maximum size is 10 MB.")

    if not filename or not filename.lower().endswith(".pdf"):
        raise InvalidInputError("Only PDF files (.pdf) are allowed.")

    # Every real PDF starts with the bytes "%PDF", whatever its name says
    if not data.startswith(b"%PDF"):
        raise InvalidInputError("This file is not a valid PDF.")


def read_text(data: bytes) -> str:
    """Returns all the text in the PDF, page by page."""
    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            pages = [page.get_text() for page in pdf]
    except Exception:
        raise InvalidInputError("This PDF could not be opened. It may be broken or password-protected.")

    text = "\n".join(pages).strip()

    # Scanned PDFs are only pictures of pages, so there is no text to read
    if len(text) < 20:
        raise InvalidInputError("No readable text was found. The PDF may be a scan (image only).")

    return text


def cut_text(text: str) -> tuple[str, bool]:
    """Cuts a long document to the size the AI accepts. Also says if anything was cut."""
    data = text.encode("utf-8", errors="ignore")
    if len(data) <= MAX_TEXT_BYTES:
        return text, False

    # errors="ignore" drops the last letter if the cut went through the middle of it
    return data[:MAX_TEXT_BYTES].decode("utf-8", errors="ignore"), True
