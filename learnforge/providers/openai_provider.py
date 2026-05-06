"""OpenAI provider (compatible with any OpenAI-spec endpoint)."""
from __future__ import annotations

import logging

from learnforge.providers.base import AIProvider

logger = logging.getLogger(__name__)


class OpenAIProvider(AIProvider):
    """Calls the OpenAI Chat Completions API."""

    def __init__(self, model: str = "gpt-4o-mini") -> None:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError(
                "The 'openai' package is required. Install it:\n"
                "  pip install 'learnforge[openai]'  or  pip install openai"
            ) from exc

        from learnforge.utils.config import get_settings

        api_key = get_settings().openai_api_key
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not set. Add it to your .env file.")

        self._client = OpenAI(api_key=api_key)
        self._model = model
        logger.debug("OpenAIProvider initialised with model=%s", model)

    @property
    def name(self) -> str:
        return f"openai/{self._model}"

    def complete(self, prompt: str, system: str = "") -> str:
        messages: list[dict] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        response = self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            max_tokens=2048,
        )
        return response.choices[0].message.content or ""
