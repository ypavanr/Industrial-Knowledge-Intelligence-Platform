import json
import logging
import requests
from typing import Dict, Any, Optional
from app.core.config import settings

logger = logging.getLogger("api")

class LLMInterface:
    def __init__(self, provider: str = "ollama", endpoint: str = "http://localhost:11434/api/generate", model: str = "llama3.1", temperature: float = 0.1):
        self.provider = provider
        self.endpoint = endpoint
        self.model = model
        self.temperature = temperature
        
    def generate_json(self, prompt: str) -> Optional[Dict[str, Any]]:
        """
        Generates JSON using the configured LLM provider.
        """
        if self.provider == "ollama":
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "format": "json",
                "options": {
                    "temperature": self.temperature
                }
            }
            try:
                response = requests.post(self.endpoint, json=payload, timeout=120)
                response.raise_for_status()
                result_text = response.json().get("response", "{}")
                return json.loads(result_text)
            except Exception as e:
                logger.error(f"LLM Error: {e}")
                return None
        elif self.provider == "openai":
            # Extendable for OpenAI
            logger.error("OpenAI provider not yet fully implemented in LLMInterface.")
            return None
        elif self.provider == "gemini":
            # Extendable for Gemini
            logger.error("Gemini provider not yet fully implemented in LLMInterface.")
            return None
        else:
            raise NotImplementedError(f"Provider {self.provider} not implemented.")

    def generate(self, prompt: str) -> str:
        """
        Generates plain text using the configured LLM provider.
        """
        if self.provider == "ollama":
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False
            }
            try:
                response = requests.post(self.endpoint, json=payload, timeout=120)
                response.raise_for_status()
                return response.json().get("response", "")
            except Exception as e:
                logger.error(f"LLM Error: {e}")
                return f"Error: Unable to generate response ({e})"
        else:
            raise NotImplementedError(f"Provider {self.provider} not implemented for plain text generation.")
