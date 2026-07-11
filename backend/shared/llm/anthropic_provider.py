from shared.config import get_settings

from .base import LLMProvider


class AnthropicProvider(LLMProvider):
    def __init__(self) -> None:
        import anthropic

        settings = get_settings()
        self._model = settings.anthropic_model
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    def complete(self, prompt: str) -> str:
        response = self._client.messages.create(
            model=self._model,
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(block.text for block in response.content if block.type == "text")
