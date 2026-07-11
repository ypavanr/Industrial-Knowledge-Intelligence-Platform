"""Pluggable LLM provider interface. Business logic (prompting, response
parsing, retry policy) never talks to a provider SDK directly — it only
depends on this interface, so swapping Anthropic/OpenAI/Ollama is an
env-var change (`LLM_PROVIDER`), not a code change.
"""
from abc import ABC, abstractmethod


class LLMProvider(ABC):
    @abstractmethod
    def complete(self, prompt: str) -> str:
        """Sends the prompt to the model and returns its raw text response."""
        raise NotImplementedError
