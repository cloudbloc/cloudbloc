"""One input contract for tool discovery and dispatch."""
from dataclasses import dataclass

from jsonschema import Draft202012Validator
from referencing import Registry


class ToolError(ValueError):
    """A message deliberately written for the caller. Never include backend data."""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    validator: Draft202012Validator
    approval_required: bool = False

    def describe(self) -> dict:
        return {
            "name": self.name,
            "description": self.description + (" [Requires operator approval]" if self.approval_required else ""),
            "inputSchema": self.validator.schema,
        }


def _properties(adapter, name: str, fields: list[str]) -> dict:
    per_tool = getattr(adapter, "field_schema", None)
    if per_tool is not None:
        return {field: per_tool(name, field) for field in fields}
    legacy = getattr(adapter, "schema", None)
    if legacy is not None:
        return {field: legacy(field) for field in fields}
    return {field: {"type": "string"} for field in fields}


def compile_tools(adapter) -> dict[str, Tool]:
    """Validate trusted plugin declarations once, without remote schema retrieval."""
    tools = {}
    for name, (description, fields) in adapter.tools.items():
        fields = list(fields)
        schema = {
            "type": "object",
            "properties": _properties(adapter, name, fields),
            "required": fields,
            "additionalProperties": False,
        }
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema, registry=Registry())
        tools[name] = Tool(name, description, validator, name in getattr(adapter, "approval_tools", ()))
    return tools
