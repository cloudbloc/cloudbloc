"""Optional decorator API implementing the existing adapter contract."""
import inspect
import re
from collections.abc import Callable


class Toolkit:
    """Register functions on one adapter instance, without a global registry."""

    def __init__(self):
        self.tools = {}
        self.approval_tools = set()
        self._schemas = {}
        self._handlers = {}

    def tool(self, name: str, /, **fields: dict) -> Callable:
        """Use the handler docstring for discovery. All inputs are required."""
        def register(handler: Callable) -> Callable:
            if name in self.tools or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,128}", name):
                raise ValueError("Duplicate or invalid tool name")
            description = inspect.getdoc(handler)
            if not description or inspect.iscoroutinefunction(handler):
                raise ValueError("Provide a documented synchronous function")
            parameters = inspect.signature(handler).parameters
            allowed = (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
            if parameters.keys() != fields.keys() or any(
                param.kind not in allowed or param.default is not inspect.Parameter.empty
                for param in parameters.values()
            ):
                raise ValueError("Handler parameters must match the required fields")
            self.tools[name] = (description, list(fields))
            self._schemas[name] = fields
            self._handlers[name] = handler
            return handler

        return register

    def field_schema(self, name: str, field: str) -> dict:
        return self._schemas[name][field]

    def run(self, name: str, args: dict):
        return self._handlers[name](**args)
