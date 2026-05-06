"""Anthropic Claude provider."""
from __future__ import annotations

import logging

from learnforge.providers.base import AIProvider

logger = logging.getLogger(__name__)


class AnthropicProvider(AIProvider):
    """Calls Anthropic's Messages API."""

    def __init__(self, model: str = "claude-sonnet-4-6") -> None:
        try:
            import anthropic
        except ImportError as exc:
            raise RuntimeError(
                "The 'anthropic' package is required. Install it:\n"
                "  pip install 'learnforge[anthropic]'  or  pip install anthropic"
            ) from exc

        from learnforge.utils.config import get_settings

        api_key = get_settings().anthropic_api_key
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Add it to your .env file."
            )

        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model
        logger.debug("AnthropicProvider initialised with model=%s", model)

    @property
    def name(self) -> str:
        return f"anthropic/{self._model}"

    def complete(self, prompt: str, system: str = "") -> str:
        kwargs: dict = {
            "model": self._model,
            "max_tokens": 2048,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            kwargs["system"] = system

        response = self._client.messages.create(**kwargs)
        return response.content[0].text
