"""Check a trusted local configuration snapshot without extracting it."""
import argparse
import hashlib
from pathlib import Path
import sqlite3
import tarfile


def verify(root):
    hashes = {}
    for line in (root / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        hashes[name] = digest
    databases = ["state.db", "nextcloud.db", "home-assistant_v2.db"]
    for name in ["settings.tar.gz"] + ["databases/" + db for db in databases]:
        sha = hashlib.sha256()
        with (root / name).open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                sha.update(block)
        if sha.hexdigest() != hashes.get(name):
            raise ValueError("Missing or mismatched checksum for " + name)
    with tarfile.open(root / "settings.tar.gz", "r|gz") as archive:
        files = {item.name for item in archive if item.isfile() and item.size}
    if "var/lib/rancher/k3s/server/token" not in files:
        raise ValueError("Missing K3s server token")
    if not any(name.endswith("/config/config.php") for name in files):
        raise ValueError("Missing application configuration")
    for db in databases:
        uri = (root / "databases" / db).resolve().as_uri()
        conn = sqlite3.connect(uri + "?mode=ro&immutable=1", uri=True)
        try:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone():
                raise ValueError("Missing tables in " + db)
            if conn.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                raise ValueError("Integrity check failed for " + db)
        finally:
            conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    verify(parser.parse_args().directory)
    print("Configuration snapshot checks passed")
