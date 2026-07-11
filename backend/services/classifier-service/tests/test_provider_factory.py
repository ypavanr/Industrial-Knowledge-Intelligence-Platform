import pytest

from shared.config import get_settings


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_factory_selects_anthropic(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    get_settings.cache_clear()

    from shared.llm.anthropic_provider import AnthropicProvider
    from shared.llm.factory import get_llm_provider

    assert isinstance(get_llm_provider(), AnthropicProvider)


def test_factory_selects_openai(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    get_settings.cache_clear()

    from shared.llm.factory import get_llm_provider
    from shared.llm.openai_provider import OpenAIProvider

    assert isinstance(get_llm_provider(), OpenAIProvider)


def test_factory_selects_ollama(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    get_settings.cache_clear()

    from shared.llm.factory import get_llm_provider
    from shared.llm.ollama_provider import OllamaProvider

    assert isinstance(get_llm_provider(), OllamaProvider)


def test_factory_rejects_unknown_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "some-other-llm")
    get_settings.cache_clear()

    from shared.llm.factory import get_llm_provider

    with pytest.raises(ValueError):
        get_llm_provider()
