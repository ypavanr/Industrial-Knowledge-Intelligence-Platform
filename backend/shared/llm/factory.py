from shared.config import get_settings

from .base import LLMProvider


def get_llm_provider() -> LLMProvider:
    provider = get_settings().llm_provider.lower()

    if provider == "anthropic":
        from .anthropic_provider import AnthropicProvider

        return AnthropicProvider()
    if provider == "openai":
        from .openai_provider import OpenAIProvider

        return OpenAIProvider()
    if provider == "ollama":
        from .ollama_provider import OllamaProvider

        return OllamaProvider()

    raise ValueError(f"unsupported LLM_PROVIDER={provider!r} (expected anthropic | openai | ollama)")
