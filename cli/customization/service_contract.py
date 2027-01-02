"""Check the editable Cloud Run service against its trusted upstream template."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from .hcl_contract import ResourceContract, source

if TYPE_CHECKING:
    from lark import Tree


def _labels(text: str, expression: Tree) -> dict[str, str]:
    if (expression.data != "expr_term" or len(expression.children) != 1
            or expression.children[0].data != "object"):
        raise ValueError("Use a literal object for service labels.")
    result = {}
    for element in expression.find_data("object_elem"):
        key, _, value = element.children
        name = source(text, key)
        if name.startswith('"') and name.endswith('"'):
            name = name[1:-1]
        raw = source(text, value)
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
    raw = source(text, expression)
    if key == "timeout" and re.fullmatch('"[1-9][0-9]{0,3}s"', raw) and int(raw[1:-2]) <= 3600:
        return raw[1:-1]
    if key == "max_instance_request_concurrency" and re.fullmatch("[1-9][0-9]{0,3}", raw) and int(raw) <= 1000:
        return int(raw)
    raise ValueError(f"Invalid literal for {key}. Use 1–3600 whole seconds or concurrency 1–1000.")


CONTRACT = ResourceContract(
    "google_cloud_run_v2_service", "app",
    {None: ("labels",), "template": ("timeout", "max_instance_request_concurrency")},
    _literal,
)


def validate(upstream: str, custom: str) -> dict:
    return CONTRACT.validate(upstream, custom)
