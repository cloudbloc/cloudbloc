"""Structural contracts. Adapters can implement these without inheriting them."""
from collections.abc import Mapping, Sequence
from typing import Protocol


class ToolError(ValueError):
    """An intentionally public message with no private backend details."""


class Adapter(Protocol):
    @property
    def tools(self) -> Mapping[str, tuple[str, Sequence[str]]]: ...

    def run(self, name: str, args: dict) -> object: ...


class ApprovalStore(Protocol):
    def submit(self, name: str, args: dict) -> str: ...

    def preview(self, request_id: str) -> tuple[str, dict]: ...

    def consume(self, request_id: str, name: str, args: dict) -> None:
        """Atomically claim this exact request or raise ToolError."""
        ...
