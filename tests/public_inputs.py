"""Keep deployment-specific values outside public Terraform defaults."""

import re
import subprocess
from pathlib import Path


def main() -> None:
    tracked = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
    for name in tracked:
        path = Path(name)
        if name.endswith("backend/prd.conf"):
            raise SystemExit(f"{name} should be a private backend configuration")
        if path.suffix != ".tf" or path.is_symlink():
            continue
        source = path.read_text()
        if re.search(r'(?m)^\s*cloudflared_tunnel_id\s*=\s*"[0-9a-f-]{36}"', source):
            raise SystemExit(f"{name} contains a literal tunnel ID")
        for key in ("project_id", "tiny_user", "tiny_host", "jellyfin_public_url"):
            block = re.search(rf'(?ms)^variable "{key}" *\{{([^}}]*)\}}', source)
            if block and re.search(r"(?m)^\s*default\s*=", block[1]):
                raise SystemExit(f"{name} must leave {key} to the caller")


if __name__ == "__main__":
    main()
