"""Capture selected settings and standalone SQLite copies. No upload directories."""
import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import tarfile
import tempfile


def collect(root, out):
    paths = [
        "etc/apt", "etc/systemd/system", "etc/fstab", "etc/netplan",
        "opt/guardbloc", "opt/homebloc", "opt/streambloc",
        "var/lib/guardbloc/conf", "var/lib/homebloc/config",
        "var/lib/rancher/k3s/server/token",
    ]
    for optional in ("etc/rancher", "etc/docker", "var/lib/rancher/k3s/server/tls"):
        if (root / optional).exists():
            paths.append(optional)
    volumes = list((root / "var/lib/rancher/k3s/storage").glob("*_dropbloc_nextcloud-nextcloud"))
    if len(volumes) != 1 or not (volumes[0] / "config/config.php").is_file():
        raise RuntimeError("Expected exactly one Nextcloud application volume")
    for name in ("config", "custom_apps", "themes"):
        folder = volumes[0] / name
        if folder.is_dir():
            paths.append(str(folder.relative_to(root)))
    for folder in (root / "mnt/dropbloc/streambloc").glob("*/config"):
        paths.append(str(folder.relative_to(root)))

    def selected(info):
        if Path(info.name).name.startswith("home-assistant_v2.db"):
            return None
        if {"cache", "logs", "transcodes", "backups"} & set(Path(info.name).parts):
            return None
        return info

    with tarfile.open(out / "settings.tar.gz", "w:gz", compresslevel=1) as tar:
        for path in paths:
            tar.add(root / path, arcname=path, filter=selected)
    dbs = out / "databases"
    dbs.mkdir()
    for path in ("var/lib/rancher/k3s/server/db/state.db",
                 "var/lib/homebloc/config/home-assistant_v2.db",
                 "mnt/dropbloc/nextcloud-data/data/nextcloud.db"):
        src = sqlite3.connect((root / path).as_uri() + "?mode=ro", uri=True)
        dst = sqlite3.connect(dbs / Path(path).name)
        try:
            src.backup(dst, pages=512)
            if dst.execute("pragma quick_check").fetchall() != [("ok",)]:
                raise RuntimeError("SQLite check failed")
        finally:
            src.close()
            dst.close()
    with (out / "SHA256SUMS").open("w") as manifest:
        for file in [out / "settings.tar.gz", *sorted(dbs.iterdir())]:
            digest = hashlib.sha256()
            with file.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1048576), b""):
                    digest.update(chunk)
            print(digest.hexdigest(), file.relative_to(out), sep="  ", file=manifest)


def backup(root):
    os.umask(0o077)
    for key in ("RESTIC_REPOSITORY", "RESTIC_PASSWORD_FILE"):
        if not os.environ.get(key):
            raise RuntimeError("Missing " + key)
    with tempfile.TemporaryDirectory() as tmp:
        collect(root, Path(tmp))
        subprocess.run(["restic", "backup", "--tag", "homelab-config", "."], cwd=tmp, check=True)
    subprocess.run(["restic", "check"], check=True)
    subprocess.run(["restic", "forget", "--tag", "homelab-config", "--host", os.uname().nodename,
                    "--group-by", "host,tags", "--keep-daily", "7",
                    "--keep-weekly", "4", "--keep-monthly", "6"], check=True)


if __name__ == "__main__":
    backup(Path("/"))
