"""Abstract AI provider interface.

Every concrete provider implements exactly two things:
  - complete(prompt, system) → str   (synchronous, blocking)
  - name → str                       (for logging / display)

Keeping the interface minimal means providers are trivial to add and the
evaluator layer doesn't need to know which cloud service it's talking to.
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class AIProvider(ABC):
    """Base interface for all AI providers."""

    @abstractmethod
    def complete(self, prompt: str, system: str = "") -> str:
        """Send a prompt and return the model's text response.

        Args:
            prompt: The user-turn message.
            system: Optional system/instruction prompt.

        Returns:
            The model's text response as a plain string.
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable provider/model identifier for logging."""
        ...
