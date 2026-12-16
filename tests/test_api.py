"""Tests for the endpoints. The AI is replaced by fake functions, so no API key is needed."""

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app import routes
from app.main import app
from app.services.ai import AIError

client = TestClient(app)

FAKE_EXPLANATION = {"document_type": "Rental Agreement", "summary": "A rent deal."}


def make_pdf(text: str) -> bytes:
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((50, 50), text)
        return pdf.tobytes()


@pytest.fixture
def fake_ai(monkeypatch):
    """Replaces the real AI calls in routes.py with fake ones."""
    monkeypatch.setattr(routes, "explain_document", lambda text: dict(FAKE_EXPLANATION))
    monkeypatch.setattr(routes, "answer_question", lambda text, question: "The rent is 10,000.")


def upload(data: bytes, filename="contract.pdf", content_type="application/pdf"):
    return client.post("/analyze", files={"file": (filename, data, content_type)})


# ---------- Page ----------
def test_home_page():
    response = client.get("/")
    assert response.status_code == 200
    assert "OpenLaw" in response.text


def test_static_files():
    assert client.get("/static/app.js").status_code == 200


# ---------- /analyze ----------
def test_analyze_returns_explanation_and_text(fake_ai):
    response = upload(make_pdf("The tenant pays rent of 10,000 every month."))
    assert response.status_code == 200
    data = response.json()
    assert data["document_type"] == "Rental Agreement"
    assert "10,000" in data["document_text"]


def test_analyze_rejects_fake_pdf(fake_ai):
    response = upload(b"not a pdf")
    assert response.status_code == 400
    assert response.text == "This file is not a valid PDF."


def test_analyze_without_file():
    assert client.post("/analyze").status_code == 422   # FastAPI's own check


def test_analyze_shows_ai_error(monkeypatch):
    def broken_ai(text):
        raise AIError("The AI service is not responding. Please try again in a moment.")

    monkeypatch.setattr(routes, "explain_document", broken_ai)
    response = upload(make_pdf("The tenant pays rent of 10,000 every month."))
    assert response.status_code == 503
    assert "not responding" in response.text


# ---------- /ask ----------
def test_ask_returns_answer(fake_ai):
    response = client.post("/ask", json={"document_text": "Rent is 10,000.", "question": "How much is rent?"})
    assert response.status_code == 200
    assert response.json() == {"answer": "The rent is 10,000."}


def test_ask_rejects_empty_question(fake_ai):
    response = client.post("/ask", json={"document_text": "Rent is 10,000.", "question": "   "})
    assert response.status_code == 400
    assert response.text == "Please type a question."


def test_ask_rejects_long_question(fake_ai):
    response = client.post("/ask", json={"document_text": "Rent is 10,000.", "question": "a" * 1001})
    assert response.status_code == 400


def test_ask_needs_a_document(fake_ai):
    response = client.post("/ask", json={"document_text": "", "question": "How much is rent?"})
    assert response.status_code == 400
    assert response.text == "Please analyze a document first."
