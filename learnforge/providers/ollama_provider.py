"""Ollama provider — calls a locally running Ollama instance.

No API key required. Requires Ollama to be installed and running:
  https://ollama.com
"""
from __future__ import annotations

import logging

import httpx

from learnforge.providers.base import AIProvider

logger = logging.getLogger(__name__)


class OllamaProvider(AIProvider):
    """Calls the Ollama /api/generate endpoint."""

    def __init__(self, model: str = "llama3", base_url: str = "http://localhost:11434") -> None:
        self._model = model
        self._base_url = base_url.rstrip("/")
        logger.debug("OllamaProvider initialised: url=%s model=%s", self._base_url, model)

    @property
    def name(self) -> str:
        return f"ollama/{self._model}"

    def complete(self, prompt: str, system: str = "") -> str:
        payload: dict = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
        }
        if system:
            payload["system"] = system

        try:
            response = httpx.post(
                f"{self._base_url}/api/generate",
                json=payload,
                timeout=120.0,
            )
            response.raise_for_status()
        except httpx.ConnectError as exc:
            raise RuntimeError(
                f"Cannot connect to Ollama at {self._base_url}. "
                "Is Ollama running? Start it with: ollama serve"
            ) from exc

        return response.json()["response"]
