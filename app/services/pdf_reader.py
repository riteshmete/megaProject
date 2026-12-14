"""Checks the uploaded PDF and reads the text out of it."""

import pymupdf

MAX_PDF_BYTES = 10 * 1024 * 1024   # 10 MB
MAX_TEXT_CHARS = 60000             # longer documents are cut, so the AI request stays small
CUT_NOTE = "\n\n[The rest of the document was cut because it is too long.]"

# Browsers send one of these for a .pdf file ("application/octet-stream" means "unknown type").
# That's fine - the "%PDF" check below looks at the real file content anyway.
ALLOWED_PDF_TYPES = {"application/pdf", "application/x-pdf", "application/octet-stream"}


class InvalidInputError(Exception):
    """Raised when the user sent something we can't use. The message is shown to the user."""


def validate_pdf(filename: str | None, content_type: str | None, data: bytes) -> None:
    if not data:
        raise InvalidInputError("Please choose a PDF file.")

    if len(data) > MAX_PDF_BYTES:
        raise InvalidInputError("The PDF is too large. Maximum size is 10 MB.")

    if not filename or not filename.lower().endswith(".pdf"):
        raise InvalidInputError("Only PDF files (.pdf) are allowed.")

    if content_type and content_type.lower() not in ALLOWED_PDF_TYPES:
        raise InvalidInputError("Only PDF files (.pdf) are allowed.")

    # Every real PDF starts with the bytes "%PDF", whatever its name says
    if not data.startswith(b"%PDF"):
        raise InvalidInputError("This file is not a valid PDF.")


def read_text(data: bytes) -> tuple[str, bool]:
    """Returns the text in the PDF, and True if it was too long and had to be cut."""
    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            pages = [page.get_text() for page in pdf]
    except Exception:
        raise InvalidInputError("This PDF could not be opened. It may be broken or password-protected.")

    text = "\n".join(pages).strip()

    # Scanned PDFs are only pictures of pages, so there is no text to read
    if len(text) < 20:
        raise InvalidInputError("No readable text was found. The PDF may be a scan (image only).")

    if len(text) > MAX_TEXT_CHARS:
        return text[:MAX_TEXT_CHARS] + CUT_NOTE, True

    return text, False
