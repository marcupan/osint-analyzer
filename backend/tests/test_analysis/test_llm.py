"""Tests for the report-LLM seam: stub selection and the OpenAI path (mocked)."""

import langchain_openai
import pytest

from app.analysis import llm as llm_mod
from app.analysis.llm import (
    OpenAIReportLLM,
    StubReportLLM,
    default_report_llm,
)
from app.core.config import settings
from app.models.report import ReportBody


def test_stub_summarizes_context_offline() -> None:
    body = StubReportLLM().analyze("threats", "[source: a]\nNATO moved forces.")
    assert "threats" in body.summary
    assert "1 source" in body.summary  # counted the single [source: marker


def test_default_report_llm_is_stub_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "openai_api_key", "")
    assert isinstance(default_report_llm(), StubReportLLM)


def test_default_report_llm_is_openai_with_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "openai_api_key", "sk-test")
    assert isinstance(default_report_llm(), OpenAIReportLLM)


def test_openai_path_uses_structured_output(monkeypatch: pytest.MonkeyPatch) -> None:
    """The OpenAI path builds a structured-output chain and returns its ReportBody.

    ChatOpenAI is replaced with a fake so no network call happens — this closes
    the previously untested OpenAIReportLLM.analyze branch.
    """

    expected = ReportBody(summary="real analysis", key_entities=["NATO"], timeline_events=[])

    class FakeStructured:
        def invoke(self, messages: list[dict[str, str]]) -> ReportBody:
            return expected

    class FakeChatOpenAI:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        def with_structured_output(self, schema: object) -> FakeStructured:
            return FakeStructured()

    monkeypatch.setattr(langchain_openai, "ChatOpenAI", FakeChatOpenAI)
    monkeypatch.setattr(settings, "openai_api_key", "sk-test")

    body = llm_mod.OpenAIReportLLM().analyze("query", "[source: x]\ncontext")
    assert body.summary == "real analysis"
    assert body.key_entities == ["NATO"]
