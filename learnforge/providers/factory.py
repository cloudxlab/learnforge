"""Provider factory — selects the right AIProvider from env configuration.

Priority order when LEARNFORGE_PROVIDER is not set:
  1. Anthropic  (if ANTHROPIC_API_KEY is present)
  2. OpenAI     (if OPENAI_API_KEY is present)
  3. Gemini     (if GEMINI_API_KEY is present)
  4. Ollama     (if OLLAMA_BASE_URL is non-default or LEARNFORGE_PROVIDER=ollama)

Imports are deferred so missing optional dependencies only raise on use,
not on import of the module.
"""
from __future__ import annotations

import logging

from learnforge.providers.base import AIProvider
from learnforge.utils.config import get_settings

logger = logging.getLogger(__name__)


def get_provider() -> AIProvider:
    """Return the configured AI provider, raising RuntimeError if none is available."""
    settings = get_settings()
    name = settings.learnforge_provider.lower().strip()

    def _try(label: str) -> bool:
        return name == label or (name == "" and _has_key(label))

    def _has_key(label: str) -> bool:
        return {
            "anthropic": bool(settings.anthropic_api_key),
            "openai": bool(settings.openai_api_key),
            "gemini": bool(settings.gemini_api_key),
            "ollama": settings.ollama_base_url != "http://localhost:11434",
        }.get(label, False)

    if _try("anthropic"):
        from learnforge.providers.anthropic_provider import AnthropicProvider

        provider = AnthropicProvider(model=settings.anthropic_model)
        logger.info("Using provider: %s", provider.name)
        return provider

    if _try("openai"):
        from learnforge.providers.openai_provider import OpenAIProvider

        provider = OpenAIProvider(model=settings.openai_model)
        logger.info("Using provider: %s", provider.name)
        return provider

    if _try("gemini"):
        from learnforge.providers.gemini_provider import GeminiProvider

        provider = GeminiProvider(model=settings.gemini_model)
        logger.info("Using provider: %s", provider.name)
        return provider

    if name == "ollama":
        from learnforge.providers.ollama_provider import OllamaProvider

        provider = OllamaProvider(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
        )
        logger.info("Using provider: %s", provider.name)
        return provider

    raise RuntimeError(
        "No AI provider is configured.\n\n"
        "Set one of these in your .env file:\n"
        "  ANTHROPIC_API_KEY=sk-ant-...\n"
        "  OPENAI_API_KEY=sk-...\n"
        "  GEMINI_API_KEY=...\n"
        "  LEARNFORGE_PROVIDER=ollama  (+ ollama serve running locally)\n\n"
        "Copy .env.example to .env and fill in your key."
    )
