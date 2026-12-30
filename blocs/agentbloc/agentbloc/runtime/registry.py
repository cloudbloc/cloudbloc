"""Only operator-selected socket paths are reachable."""
import http.client
import json
import os
import re
import socket
from threading import Lock
from agentbloc.core.interfaces import ToolError


class Connection(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(self.timeout)
        self.sock.connect(f"/adapters/{self.host}/adapter.sock")


def exchange(adapter, payload=None):
    conn = Connection(adapter, timeout=3 if payload is None else 39)
    try:
        if payload is None:
            conn.request("GET", "/tools")
        else:
            conn.request("POST", "/call", json.dumps(payload), {"Content-Type": "application/json"})
        response = conn.getresponse()
        raw = response.read(16 * 1024 * 1024 + 1)
        if response.status != 200 or len(raw) > 16 * 1024 * 1024:
            raise RuntimeError("Adapter unavailable")
        return json.loads(raw)
    finally:
        conn.close()


class Registry:
    def __init__(self):
        self.names = json.loads(os.environ["ADAPTERS"])
        if not isinstance(self.names, list) or not self.names or not all(
                re.fullmatch("[a-z][a-z0-9-]{0,39}", n) for n in self.names):
            raise RuntimeError("Invalid adapters")
        self.lock = Lock()
        self.routes = None

    def catalog(self, refresh=False):
        with self.lock:
            if self.routes is None or refresh:
                routes = {}
                for adapter in self.names:
                    for tool in exchange(adapter):
                        name = tool["name"]
                        if name in routes or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,128}", name):
                            raise RuntimeError("Duplicate or invalid tool")
                        routes[name] = (adapter, tool)
                self.routes = routes
            return self.routes

    def run(self, name, args):
        adapter, _ = self.catalog()[name]
        answer = exchange(adapter, dict(name=name, arguments=args))
        if "error" in answer:
            raise ToolError(answer["error"])
        return answer["result"]
