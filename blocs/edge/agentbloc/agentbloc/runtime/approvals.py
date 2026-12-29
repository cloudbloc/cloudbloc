"""Operator review policy, separate from request persistence."""
import argparse
import json
import sys

from ..core.contracts import compile_tools
from ..core.interfaces import Adapter, ApprovalStore, ToolError
from ..storage.sqlite import ApprovalQueue


def decide(adapter: Adapter, queue: ApprovalStore, request_id: str, approve: bool, confirm=input) -> None:
    name, args = queue.preview(request_id)
    tool = compile_tools(adapter).get(name)
    if approve and (not tool or not tool.approval_required or not tool.validator.is_valid(args)):
        raise ToolError("Tool or input contract changed. Reject and resubmit.")
    action = "approve" if approve else "reject"
    print(json.dumps({"tool": name, "arguments": args}, indent=2, ensure_ascii=True))
    expected = f"{action} {request_id}"
    if confirm(f"Type {expected} to proceed: ") != expected:
        raise ToolError("Cancelled. Request remains pending.")
    queue.consume(request_id, name, args)
    if approve:
        try:
            adapter.run(name, args)
        except Exception:
            raise ToolError("Execution failed. Verify backend state before resubmitting.") from None
        print("Handler returned. Verify the change in the backend.")
    else:
        print("Rejected.")


def review(adapter: Adapter) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["approve", "reject"])
    parser.add_argument("request_id")
    args = parser.parse_args()
    if not sys.stdin.isatty():
        parser.error("Use an interactive operator terminal")
    try:
        decide(adapter, ApprovalQueue(), args.request_id, args.action == "approve")
    except ToolError as exc:
        parser.exit(1, str(exc) + "\n")
