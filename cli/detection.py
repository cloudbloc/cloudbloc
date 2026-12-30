"""Infer a local HTTP app from the final Dockerfile stage."""

import re
from pathlib import Path

from project import SourceApp


def dockerfile() -> Path:
    path = Path("Dockerfile")
    if path.is_symlink() or not path.is_file():
        raise ValueError("Add a Dockerfile in this directory or use --image or --demo.")
    return path


def exposed_port(contents: str) -> int:
    ports = set()
    for line in contents.splitlines():
        fields = line.split()
        if not fields:
            continue
        instruction = fields[0].upper()
        if instruction == "FROM":
            ports.clear()
        elif instruction == "EXPOSE":
            ports.update(token.lower() for token in fields[1:] if not token.lower().endswith("/udp"))
    if not ports:
        return 8080
    if len(ports) != 1 or not re.fullmatch(r"[0-9]+(/tcp)?", next(iter(ports))):
        raise ValueError("Set --port explicitly for multiple or dynamic EXPOSE values.")
    return int(ports.pop().split("/")[0])


def detect(name: str | None, port: int | None, health: str) -> SourceApp:
    path = dockerfile()
    default = re.sub("[^a-z0-9]+", "-", Path.cwd().name.lower()).strip("-")[:26].rstrip("-")
    if len(default) < 2 or default[0].isdigit():
        default = "app"
    if port is None:
        port = exposed_port(path.read_text())
    return SourceApp(default if name is None else name, port, health, path.name)
