"""Check the editable Cloud Run service against its trusted upstream template."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from lark import Lark, Token, Tree

SERVICE = ("resource", '"google_cloud_run_v2_service"', '"app"')


@lru_cache(maxsize=1)
def _parser() -> Lark:
    try:
        import hcl2
        import lark
    except ImportError as error:
        raise ValueError("Install cli/requirements-customize.txt to review custom HCL.") from error
    if (hcl2.__version__, lark.__version__) != ("7.3.1", "1.2.2"):
        raise ValueError("Use the parser versions in cli/requirements-customize.txt.")
    # Keep punctuation such as function argument expansion (...) that can
    # disappear when converting HCL to dictionaries or default parse trees.
    return lark.Lark.open("hcl2.lark", rel_to=hcl2.__file__, parser="lalr",
                          keep_all_tokens=True, propagate_positions=True)


def _shape(node: Tree | Token) -> tuple:
    """Compare every protected token and its context, ignoring comments and layout."""
    if isinstance(node, str):
        return node.type, "=" if node.type == "EQ" else str(node)
    return node.data, tuple(
        _shape(child) for child in node.children
        if isinstance(child, str) or child.data != "new_line_or_comment"
    )


def _source(text: str, node: Tree) -> str:
    return text[node.meta.start_pos:node.meta.end_pos]


def _body(text: str, parent: Tree, header: tuple[str, ...]) -> Tree:
    matches = []
    for block in parent.children:
        if block.data != "block":
            continue
        names = tuple(_source(text, item) for item in block.children
                      if not isinstance(item, str) and item.data in {"identifier", "string"})
        if names == header:
            matches.append(block.children[-2])
    if len(matches) != 1:
        raise ValueError("Expected one Cloud Run service named app and one template.")
    return matches[0]


def _labels(text: str, expression: Tree) -> dict[str, str]:
    if (expression.data != "expr_term" or len(expression.children) != 1
            or expression.children[0].data != "object"):
        raise ValueError("Use a literal object for service labels.")
    result = {}
    for element in expression.find_data("object_elem"):
        key, _, value = element.children
        name = _source(text, key)
        if name.startswith('"') and name.endswith('"'):
            name = name[1:-1]
        raw = _source(text, value)
        if not re.fullmatch("[a-z][a-z0-9_-]{0,62}", name) or not re.fullmatch('"[a-z0-9_-]{0,63}"', raw):
            raise ValueError("Use literal lowercase service labels.")
        if name in result:
            raise ValueError("Duplicate service label.")
        result[name] = raw[1:-1]
    if len(result) > 64:
        raise ValueError("Use up to 64 service labels.")
    return result


def _literal(text: str, key: str, expression: Tree) -> object:
    if key == "labels":
        return _labels(text, expression)
    raw = _source(text, expression)
    if key == "timeout" and re.fullmatch('"[1-9][0-9]{0,3}s"', raw) and int(raw[1:-2]) <= 3600:
        return raw[1:-1]
    if key == "max_instance_request_concurrency" and re.fullmatch("[1-9][0-9]{0,3}", raw) and int(raw) <= 1000:
        return int(raw)
    raise ValueError(f"Invalid literal for {key}. Use 1–3600 whole seconds or concurrency 1–1000.")


def _inspect(text: str) -> tuple[tuple, dict]:
    parser = _parser()
    from lark.exceptions import LarkError

    text = text.replace("\r\n", "\n")
    try:
        tree = parser.parse(text + "\n")
    except LarkError as error:
        raise ValueError("Invalid service.tf HCL.") from error
    service = _body(text, tree.children[0], SERVICE)
    template = _body(text, service, ("template",))
    edits = {}
    for body, allowed in ((service, {"labels"}), (template, {"timeout", "max_instance_request_concurrency"})):
        for attribute in list(body.children):
            if attribute.data != "attribute":
                continue
            name, _, value = attribute.children
            key = _source(text, name)
            if key in allowed:
                if key in edits:
                    raise ValueError(f"Duplicate service setting: {key}.")
                edits[key] = _literal(text, key, value)
                body.children.remove(attribute)
    return _shape(tree), edits


def validate(upstream: str, custom: str) -> dict:
    """Return the literal service edits for independent review of the saved plan."""
    try:
        expected, _ = _inspect(upstream)
        actual, edits = _inspect(custom)
    except RecursionError as error:
        raise ValueError("Service HCL nesting is too deep.") from error
    if actual != expected:
        raise ValueError("Only service labels, template timeout and request concurrency may change.")
    return edits
