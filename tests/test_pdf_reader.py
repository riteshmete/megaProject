from pathlib import Path

import pymupdf
import pytest

from app.services.pdf_reader import CUT_NOTE, MAX_TEXT_CHARS, InvalidInputError, read_text, validate_pdf

SAMPLES = Path(__file__).parent.parent / "Project_Testing"


def make_pdf(text: str) -> bytes:
    """Builds a small one-page PDF in memory, with the given text on it."""
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((50, 50), text)
        return pdf.tobytes()


# ---------- validate_pdf ----------
def test_accepts_a_real_pdf():
    validate_pdf("contract.pdf", "application/pdf", make_pdf("Hello"))   # no error


def test_rejects_empty_file():
    with pytest.raises(InvalidInputError, match="choose a PDF"):
        validate_pdf("contract.pdf", "application/pdf", b"")


def test_rejects_wrong_extension():
    with pytest.raises(InvalidInputError, match="Only PDF"):
        validate_pdf("contract.docx", "application/pdf", make_pdf("Hello"))


def test_rejects_wrong_content_type():
    with pytest.raises(InvalidInputError, match="Only PDF"):
        validate_pdf("contract.pdf", "image/png", make_pdf("Hello"))


def test_rejects_fake_pdf():
    # Named .pdf, but the content is plain text
    with pytest.raises(InvalidInputError, match="not a valid PDF"):
        validate_pdf("contract.pdf", "application/pdf", b"just some text")


def test_rejects_too_large_file():
    huge = b"%PDF" + b"0" * (10 * 1024 * 1024)
    with pytest.raises(InvalidInputError, match="too large"):
        validate_pdf("contract.pdf", "application/pdf", huge)


# ---------- read_text ----------
def test_reads_text():
    text, was_cut = read_text(make_pdf("This agreement is between Amol and Sneha."))
    assert "Amol and Sneha" in text
    assert was_cut is False


def test_rejects_pdf_without_text():
    with pytest.raises(InvalidInputError, match="No readable text"):
        read_text(make_pdf(""))


def test_rejects_broken_pdf():
    with pytest.raises(InvalidInputError, match="could not be opened"):
        read_text(b"%PDF-1.7 broken")


def test_cuts_very_long_documents():
    with pymupdf.open() as pdf:
        for _ in range(60):   # 60 pages full of text
            pdf.new_page().insert_text((20, 20), ("word " * 20 + "\n") * 60, fontsize=6)
        data = pdf.tobytes()

    text, was_cut = read_text(data)
    assert was_cut is True
    assert len(text) == MAX_TEXT_CHARS + len(CUT_NOTE)
    assert text.endswith(CUT_NOTE)


def test_reads_sample_english_pdf():
    text, _ = read_text((SAMPLES / "Service Agreement_with names.pdf").read_bytes())
    assert "Arjun Mehta" in text


def test_reads_sample_marathi_pdf():
    text, _ = read_text((SAMPLES / "परस्पर संमतीने घटस्फोटाचा करारनामा_1.pdf").read_bytes())
    assert "देशमुख" in text
