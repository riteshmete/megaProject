"""Tests for the endpoints. The AI is replaced by fake functions, so no API key is needed."""

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app import routes
from app.main import app
from app.rate_limit import analyze_limit, ask_limit
from app.schemas import Analysis
from app.services.ai import AIError

client = TestClient(app)


def make_pdf(text: str) -> bytes:
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((50, 50), text)
        return pdf.tobytes()


@pytest.fixture(autouse=True)
def reset_rate_limits():
    """Every test starts with fresh limits, so tests don't use up each other's requests."""
    analyze_limit.reset()
    ask_limit.reset()


@pytest.fixture
def fake_ai(monkeypatch):
    """Replaces the real AI calls in routes.py with fake ones."""
    monkeypatch.setattr(routes, "explain_document",
                        lambda text: Analysis(document_type="Rental Agreement", summary="A rent deal."))
    monkeypatch.setattr(routes, "answer_question", lambda text, question: "The rent is 10,000.")


def upload(data: bytes, filename="contract.pdf", content_type="application/pdf"):
    return client.post("/analyze", files={"file": (filename, data, content_type)})


def ask(question="How much is rent?", document_text="Rent is 10,000."):
    return client.post("/ask", json={"document_text": document_text, "question": question})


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
    assert data["was_cut"] is False
    assert data["warnings"] == []          # sections the AI left out are still there, empty
    assert data["fairness"]["favored_party"] == "Balanced"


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
    response = ask()
    assert response.status_code == 200
    assert response.json() == {"answer": "The rent is 10,000."}


def test_ask_rejects_empty_question(fake_ai):
    response = ask(question="   ")
    assert response.status_code == 400
    assert response.text == "Please type a question."


def test_ask_rejects_long_question(fake_ai):
    assert ask(question="a" * 1001).status_code == 400


def test_ask_needs_a_document(fake_ai):
    response = ask(document_text="")
    assert response.status_code == 400
    assert response.text == "Please analyze a document first."


# ---------- Rate limits ----------
def test_analyze_is_limited_to_10_per_hour(fake_ai):
    pdf = make_pdf("The tenant pays rent of 10,000 every month.")
    for _ in range(10):
        assert upload(pdf).status_code == 200

    response = upload(pdf)
    assert response.status_code == 429
    assert "10 times per 60 minutes" in response.text


def test_ask_is_limited_to_60_per_hour(fake_ai):
    for _ in range(60):
        assert ask().status_code == 200
    assert ask().status_code == 429
