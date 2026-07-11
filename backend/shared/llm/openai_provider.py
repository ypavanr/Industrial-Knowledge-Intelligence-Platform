from shared.config import get_settings

from .base import LLMProvider


class OpenAIProvider(LLMProvider):
    def __init__(self) -> None:
        from openai import OpenAI

        settings = get_settings()
        self._model = settings.openai_model
        self._client = OpenAI(api_key=settings.openai_api_key)

    def complete(self, prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content or ""
