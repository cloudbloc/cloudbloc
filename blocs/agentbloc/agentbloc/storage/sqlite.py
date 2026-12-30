"""Short-lived, adapter-local requests. Only the operator CLI consumes them."""
import json
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path

from ..core.interfaces import ToolError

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
