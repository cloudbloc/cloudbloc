"""Discover and bind typed methods."""
import inspect

from types import UnionType
from typing import Union, get_args, get_origin, get_type_hints

from .toolkit import Toolkit
from ..core.interfaces import Adapter


def _schema(hint) -> dict:
    primitive = {str: "string", int: "integer", float: "number", bool: "boolean",
                 type(None): "null"}
    if hint in primitive:
        return {"type": primitive[hint]}
    origin, args = get_origin(hint), get_args(hint)
    if origin is list and len(args) == 1:
        return {"type": "array", "items": _schema(args[0])}
    if origin is dict and len(args) == 2 and args[0] is str:
        return {"type": "object", "additionalProperties": _schema(args[1])}
    if origin in (Union, UnionType):
        return {"anyOf": [_schema(member) for member in args]}
    raise TypeError(f"Unsupported tool input annotation: {hint!r}")


def _methods(cls: type) -> list[str]:
    return [name for name, fn in inspect.getmembers(cls, inspect.isfunction)
            if hasattr(fn, "_agentbloc_approval")]


def bind(instance) -> Adapter:
    """Adapt marked methods to the same contract as existing plugins."""
    names = _methods(type(instance))
    if not names:
        return instance
    if isinstance(instance, Toolkit) or hasattr(instance, "tools"):
        raise TypeError("Choose one registration style per adapter")
    adapter = Toolkit()
    for name in names:
        handler = getattr(instance, name)
        if not inspect.ismethod(handler) or name.startswith("_"):
            raise TypeError("Use a public instance method")
        hints = get_type_hints(handler)
        fields = {}
        for key in inspect.signature(handler).parameters:
            if key not in hints:
                raise TypeError(f"Missing input type for {name}.{key}")
            fields[key] = _schema(hints[key])
        adapter.tool(name, **fields)(handler)
        if handler._agentbloc_approval:
            adapter.approval_tools.add(name)
    return adapter


def load_adapter() -> Adapter:
    """Prefer the explicit Adapter export, otherwise find one local tool class."""
    import plugin

    factory = getattr(plugin, "Adapter", None)
    if factory is None:
        classes = [cls for _, cls in inspect.getmembers(plugin, inspect.isclass)
                   if cls.__module__ == plugin.__name__ and _methods(cls)]
        if len(classes) != 1:
            raise TypeError("Export Adapter or define one class with @tool methods")
        factory = classes[0]
    return bind(factory())
