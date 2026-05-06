"""Google Gemini provider."""
from __future__ import annotations

import logging

from learnforge.providers.base import AIProvider

logger = logging.getLogger(__name__)


class GeminiProvider(AIProvider):
    """Calls Google's Generative AI (Gemini) API."""

    def __init__(self, model: str = "gemini-1.5-flash") -> None:
        try:
            import google.generativeai as genai
        except ImportError as exc:
            raise RuntimeError(
                "The 'google-generativeai' package is required. Install it:\n"
                "  pip install 'learnforge[google]'  or  pip install google-generativeai"
            ) from exc

        from learnforge.utils.config import get_settings

        api_key = get_settings().gemini_api_key
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not set. Add it to your .env file.")

        genai.configure(api_key=api_key)
        self._model_client = genai.GenerativeModel(model)
        self._model_name = model
        logger.debug("GeminiProvider initialised with model=%s", model)

    @property
    def name(self) -> str:
        return f"gemini/{self._model_name}"

    def complete(self, prompt: str, system: str = "") -> str:
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        response = self._model_client.generate_content(full_prompt)
        return response.text
