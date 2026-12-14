"""Tests for ai.py: retrying, and cleaning up the AI's answer. Groq is replaced by a fake client."""

import json

import groq
import httpx
import pytest

from app.services import ai
from app.services.ai import AIError, explain_document


def groq_error(error_class, status):
    """Builds a Groq error, the way the groq library would raise it."""
    request = httpx.Request("POST", "https://api.groq.com")
    return error_class("fake error", response=httpx.Response(status, request=request), body=None)


class FakeGroq:
    """Pretends to be groq.Groq. Gives back the prepared replies one by one.
    A reply that is an Exception is raised instead of returned."""

    replies = []
    calls = 0

    def __init__(self, api_key):
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        FakeGroq.calls += 1
        reply = FakeGroq.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        message = type("Message", (), {"content": reply})
        choice = type("Choice", (), {"message": message})
        return type("Completion", (), {"choices": [choice]})


@pytest.fixture
def fake_groq(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(ai.groq, "Groq", FakeGroq)
    monkeypatch.setattr(ai, "RETRY_WAIT_SECONDS", 0)   # don't really wait in tests
    FakeGroq.calls = 0
    return FakeGroq


GOOD_ANSWER = json.dumps({"document_type": "NDA", "summary": "Keep secrets."})


def test_reads_a_good_answer(fake_groq):
    fake_groq.replies = [GOOD_ANSWER]
    analysis = explain_document("some text")
    assert analysis.document_type == "NDA"
    assert fake_groq.calls == 1


def test_tries_again_when_the_service_fails_once(fake_groq):
    fake_groq.replies = [groq_error(groq.InternalServerError, 503), GOOD_ANSWER]
    assert explain_document("some text").document_type == "NDA"
    assert fake_groq.calls == 2


def test_gives_up_after_two_failures(fake_groq):
    fake_groq.replies = [groq_error(groq.InternalServerError, 503), groq_error(groq.InternalServerError, 503)]
    with pytest.raises(AIError, match="not responding"):
        explain_document("some text")


def test_does_not_retry_a_wrong_api_key(fake_groq):
    fake_groq.replies = [groq_error(groq.AuthenticationError, 401)]
    with pytest.raises(AIError, match="GROQ_API_KEY is wrong"):
        explain_document("some text")
    assert fake_groq.calls == 1


def test_asks_again_when_the_answer_is_not_json(fake_groq):
    fake_groq.replies = ["this is not JSON", GOOD_ANSWER]
    assert explain_document("some text").document_type == "NDA"


def test_gives_up_when_the_answer_is_never_json(fake_groq):
    fake_groq.replies = ["not JSON", "still not JSON"]
    with pytest.raises(AIError, match="couldn't read"):
        explain_document("some text")


def test_cleans_up_a_messy_answer(fake_groq):
    fake_groq.replies = [json.dumps({
        "summary": None,                                        # null -> default
        "parties": [{"name": "Amol", "role": "Tenant"}],        # object -> text
        "warnings": [{"title": "Late fee", "level": "HIGH risk"}],
        # "fairness" and "clauses" are missing
    })]
    analysis = explain_document("some text")
    assert analysis.summary == ""
    assert analysis.parties == ["Amol - Tenant"]
    assert analysis.warnings[0].level == "High"
    assert analysis.fairness.favored_party == "Balanced"
    assert analysis.clauses == []


def test_keeps_only_laws_from_the_checked_list(fake_groq):
    fake_groq.replies = [json.dumps({"related_laws": [
        {"law_id": "contract_act", "clause": "Late payment", "why": "Penalty for breach."},
        {"law_id": "invented_act", "clause": "x", "why": "This law doesn't exist."},
    ]})]
    analysis = explain_document("some text")
    assert [law.name for law in analysis.related_laws] == ["The Indian Contract Act, 1872"]
    assert analysis.related_laws[0].url.startswith("https://indiacode.gov.in/act/")


def test_needs_an_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(AIError, match="no GROQ_API_KEY"):
        explain_document("some text")
