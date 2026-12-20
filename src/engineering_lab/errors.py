"""Validation error types."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Finding:
    """A single validation result."""

    path: str
    message: str
    severity: str = "error"

    def format(self) -> str:
        return f"{self.severity.upper()}: {self.path}: {self.message}"


class ValidationError(Exception):
    """Raised when validation cannot continue."""
