"""Compare guarded HCL files without evaluating Terraform expressions."""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from lark import Lark, Token, Tree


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


def source(text: str, node: Tree) -> str:
    return text[node.meta.start_pos:node.meta.end_pos]


def _body(text: str, parent: Tree, header: tuple[str, ...]) -> Tree:
    matches = []
    for block in parent.children:
        if block.data != "block":
            continue
        names = tuple(source(text, item) for item in block.children
                      if not isinstance(item, str) and item.data in {"identifier", "string"})
        if names == header:
            matches.append(block.children[-2])
    if len(matches) != 1:
        raise ValueError("Expected exactly one matching resource and editable block.")
    return matches[0]


@dataclass(frozen=True)
class ResourceContract:
    """Allow literals on one resource or its direct children. Compare everything else."""

    resource: str
    name: str
    editable: Mapping[str | None, Collection[str]]
    literal: Callable[[str, str, Tree], object]

    def validate(self, upstream: str, custom: str) -> dict:
        try:
            expected, _ = self._inspect(upstream)
            actual, edits = self._inspect(custom)
        except RecursionError as error:
            raise ValueError("Terraform nesting is too deep.") from error
        if actual != expected:
            raise ValueError("Protected Terraform changed. Check the editable fields in cloudbloc inspect.")
        return edits

    def _inspect(self, text: str) -> tuple[tuple, dict]:
        parser = _parser()
        from lark.exceptions import LarkError

        text = text.replace("\r\n", "\n")
        try:
            tree = parser.parse(text + "\n")
        except LarkError as error:
            raise ValueError("Invalid Terraform HCL.") from error
        header = ("resource", f'"{self.resource}"', f'"{self.name}"')
        resource = _body(text, tree.children[0], header)
        edits = {}
        for block, allowed in self.editable.items():
            body = resource if block is None else _body(text, resource, (block,))
            for attribute in list(body.children):
                if attribute.data != "attribute":
                    continue
                name, _, value = attribute.children
                key = source(text, name)
                if key in allowed:
                    if key in edits:
                        raise ValueError(f"Duplicate setting: {key}.")
                    edits[key] = self.literal(text, key, value)
                    body.children.remove(attribute)
        return _shape(tree), edits
