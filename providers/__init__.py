"""Provider interface for read-only planning integrations."""
from typing import Protocol

class Provider(Protocol):
    def call(self, operation: str, guest: dict) -> dict:
        """Return authoritative observation for the exact guest."""
        ...