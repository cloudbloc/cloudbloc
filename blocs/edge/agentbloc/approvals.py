"""Short-lived, adapter-local requests. Only the operator CLI consumes them."""
import argparse
import json
import secrets
import sqlite3
import sys
import time
from contextlib import closing, contextmanager
from pathlib import Path

from contract import ToolError, compile_tools

TTL = 900
MAX_PENDING = 64
MAX_BYTES = 32768


class ApprovalQueue:
    def __init__(self, path: Path = Path("/tmp/agentbloc-approvals/queue.sqlite")):
        self.path = path

    @contextmanager
    def _transaction(self):
        self.path.parent.mkdir(mode=0o700, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS pending "
                       "(id TEXT PRIMARY KEY, expires REAL, tool TEXT, arguments TEXT)")
            db.execute("DELETE FROM pending WHERE expires <= ?", (time.time(),))
            yield db

    def submit(self, name: str, args: dict) -> str:
        payload = json.dumps(args, allow_nan=False)
        if len(payload) > MAX_BYTES:
            raise ToolError("Approval request too large")
        request_id = secrets.token_hex(16)
        with self._transaction() as db:
            if db.execute("SELECT count(*) FROM pending").fetchone()[0] >= MAX_PENDING:
                raise ToolError("Approval queue full")
            db.execute("INSERT INTO pending VALUES (?, ?, ?, ?)",
                       (request_id, time.time() + TTL, name, payload))
        return request_id

    def preview(self, request_id: str) -> tuple[str, dict]:
        with self._transaction() as db:
            row = db.execute("SELECT tool, arguments FROM pending WHERE id = ?",
                             (request_id,)).fetchone()
        if row is None:
            raise ToolError("Unknown, expired or already reviewed request")
        return row[0], json.loads(row[1])

    def consume(self, request_id: str, name: str, args: dict) -> None:
        # Commit the claim before invoking a backend. Never silently retry a write.
        with self._transaction() as db:
            deleted = db.execute("DELETE FROM pending WHERE id = ? AND tool = ? AND arguments = ?",
                                 (request_id, name, json.dumps(args, allow_nan=False)))
        if deleted.rowcount != 1:
            raise ToolError("Expired, changed or already reviewed request")


def decide(adapter, queue: ApprovalQueue, request_id: str, approve: bool, confirm=input) -> None:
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


def review(adapter) -> None:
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
