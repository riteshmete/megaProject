"""Tests for the app. The AI is replaced by fake answers, so no API key is needed."""

import json
from pathlib import Path

import groq
import httpx
import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas import Analysis
from app.services import ai
from app.services.pdf_reader import MAX_PDF_BYTES, MAX_TEXT_BYTES, cut_text, read_text

client = TestClient(app)

ROOT = Path(__file__).parent.parent
SAMPLE = json.loads((ROOT / "app/static/sample.json").read_text(encoding="utf-8"))
AI_ANSWER = json.dumps({key: SAMPLE[key] for key in Analysis.model_fields})


def make_pdf(text: str, **save_options) -> bytes:
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((50, 50), text)
        return pdf.tobytes(**save_options)


def upload(data: bytes, filename="contract.pdf", content_type="application/pdf"):
    return client.post("/analyze", files={"file": (filename, data, content_type)})


def api_error(error_class, status: int):
    response = httpx.Response(status, request=httpx.Request("POST", "https://api.groq.com"))
    return error_class("failed", response=response, body=None)


@pytest.fixture
def fake_ai(monkeypatch):
    """Replaces the AI. Put answers (or errors) in the list, they are used one by one."""
    answers = []

    def fake_ask_ai(instructions, message, model, response_format=None):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(ai, "ask_ai", fake_ask_ai)
    return answers


# ---------- Page ----------
@pytest.mark.parametrize("url", ["/", "/health", "/static/script.js", "/static/style.css", "/static/sample.json"])
def test_pages_open(url):
    response = client.get(url)
    assert response.status_code == 200
    assert response.headers["X-Frame-Options"] == "SAMEORIGIN"


# ---------- /analyze ----------
def test_analyze(fake_ai):
    fake_ai.append(AI_ANSWER)
    # Some browsers send "application/octet-stream" for a PDF, and that must work too
    response = upload(make_pdf("The rent is 10,000 every month."), content_type="application/octet-stream")
    assert response.status_code == 200
    assert response.json()["document_type"] == SAMPLE["document_type"]
    assert "10,000" in response.json()["document_text"]
    assert response.json()["was_cut"] is False


@pytest.mark.parametrize("data, filename, message", [
    (b"", "contract.pdf", "empty"),
    (b"just some text", "contract.pdf", "not a valid PDF"),
    (b"%PDF-1.7 broken", "contract.pdf", "could not be opened"),
    (b"%PDF" + b"0" * MAX_PDF_BYTES, "contract.pdf", "too large"),
    (make_pdf("The rent is 10,000 every month."), "contract.docx", "Only PDF"),
    (make_pdf(""), "scan.pdf", "No readable text"),
    (make_pdf("The rent is 10,000 every month.", encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="secret"),
     "locked.pdf", "password"),
], ids=["empty", "fake", "broken", "too large", "wrong name", "scan", "locked"])
def test_analyze_rejects_bad_files(data, filename, message):
    response = upload(data, filename)
    assert response.status_code == 400
    assert message in response.json()["error"]


def test_analyze_without_file():
    response = client.post("/analyze")
    assert response.status_code == 422
    assert "error" in response.json()


# ---------- When the AI fails ----------
@pytest.mark.parametrize("failure", [api_error(groq.RateLimitError, 429), "not json"])
def test_second_model_is_used_when_the_first_fails(fake_ai, failure):
    fake_ai += [failure, AI_ANSWER]
    assert upload(make_pdf("The rent is 10,000 every month.")).status_code == 200


def test_message_when_both_models_are_busy(fake_ai):
    fake_ai += [api_error(groq.RateLimitError, 429)] * 2
    response = upload(make_pdf("The rent is 10,000 every month."))
    assert response.status_code == 503
    assert "wait a minute" in response.json()["error"]


def test_message_when_the_key_is_missing(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    response = upload(make_pdf("The rent is 10,000 every month."))
    assert response.status_code == 503
    assert "GROQ_API_KEY" in response.json()["error"]


# ---------- /ask ----------
def test_ask(fake_ai):
    fake_ai.append("The rent is 10,000.")
    response = client.post("/ask", json={"document_text": "Rent is 10,000.", "question": "How much is rent?"})
    assert response.json() == {"answer": "The rent is 10,000."}


@pytest.mark.parametrize("text, question, message", [
    ("Rent is 10,000.", "   ", "type a question"),
    ("Rent is 10,000.", "a" * 1001, "under 1000"),
    ("", "How much is rent?", "analyze a document first"),
])
def test_ask_rejects_bad_input(text, question, message):
    response = client.post("/ask", json={"document_text": text, "question": question})
    assert response.status_code == 400
    assert message in response.json()["error"]


# ---------- Reading PDFs ----------
def test_long_documents_are_cut():
    text, was_cut = cut_text("करार " * 10_000)
    assert was_cut
    assert len(text.encode("utf-8")) <= MAX_TEXT_BYTES
    assert cut_text("short text") == ("short text", False)


def test_reads_every_sample_pdf():
    samples = list((ROOT / "Project_Testing").glob("*.pdf"))
    assert samples
    for sample in samples:
        assert len(read_text(sample.read_bytes())) > 20
