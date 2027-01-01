"""Check a dedicated Searchbloc demo via a loopback-only kubectl port-forward."""

import argparse
import json
import sys
import time
from http.client import HTTPConnection, HTTPException

INDEX = "/indexes/searchbloc-demo"
DOCUMENTS = [
    {"id": "board", "name": "Alpine snowboard"},
    {"id": "boots", "name": "Winter boots"},
]


def request(path: str, key: str = "", body: object = None, *, expected: int = 200) -> dict:
    conn = HTTPConnection("127.0.0.1", 17700, timeout=5)
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    try:
        payload = None if body is None else json.dumps(body)
        conn.request("GET" if body is None else "POST", path, payload, headers)
        response = conn.getresponse()
        if response.status != expected:
            raise RuntimeError(f"Expected HTTP {expected} from {path}, received {response.status}.")
        return json.load(response)
    finally:
        conn.close()


def seed(key: str) -> None:
    task = request(f"{INDEX}/documents?primaryKey=id", key, DOCUMENTS, expected=202)
    task_id = int(task["taskUid"])
    for _ in range(60):
        status = request(f"/tasks/{task_id}", key)["status"]
        if status == "succeeded":
            return
        if status not in ("enqueued", "processing"):
            raise RuntimeError("Indexing failed. Inspect the task in Meilisearch.")
        time.sleep(0.5)
    raise RuntimeError("Indexing timed out.")


def check(key: str, *, write: bool) -> None:
    if not key:
        raise ValueError("Pipe a demo API key on stdin.")
    if request("/health").get("status") != "available":
        raise RuntimeError("Search is unavailable.")
    request("/indexes", expected=401)
    if write:
        seed(key)
    hits = request(f"{INDEX}/search", key, {"q": "snowboard"})["hits"]
    if not any(hit.get("id") == "board" for hit in hits):
        raise RuntimeError("Demo result missing.")
    print("Healthy. Anonymous access denied. Found Alpine snowboard.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", action="store_true", help="Write two records in searchbloc-demo")
    args = parser.parse_args()
    try:
        check(sys.stdin.readline().strip(), write=args.seed)
    except (ValueError, KeyError, OSError, RuntimeError, HTTPException):
        sys.exit("Search check failed. Check the port-forward, credentials, access policy and demo index.")
