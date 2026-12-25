"""Capture selected settings and standalone SQLite copies. No upload directories."""
import hashlib
import json
import shutil
import os
from pathlib import Path
import sqlite3
import subprocess
import tarfile
import tempfile


def copy_db(source, target):
    src = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)
    try:
        dst = sqlite3.connect(target)
        try:
            src.backup(dst, pages=512)
            if dst.execute("pragma quick_check").fetchall() != [("ok",)]:
                raise RuntimeError("SQLite integrity check failed")
        finally:
            dst.close()
    finally:
        src.close()


def runtime(out):
    # These files can contain secrets. Keep them inside encrypted recovery storage.
    def save(name, value):
        (out / name).write_text(json.dumps(value, sort_keys=True))

    def read(*args):
        return json.loads(subprocess.check_output(args, timeout=90))

    if shutil.which("tailscale"):
        save("serve.json", read("tailscale", "serve", "status", "--json"))
        prefs = read("tailscale", "debug", "prefs")
        save("network.json", {k: prefs[k] for k in (
            "CorpDNS", "RouteAll", "AdvertiseRoutes", "ShieldsUp", "RunSSH", "Hostname"
        ) if k in prefs})
    if shutil.which("docker"):
        ids = subprocess.check_output(["docker", "ps", "-q"], text=True).split()
        if not ids:
            raise RuntimeError("No running containers found")
        save("containers.json", read("docker", "inspect", *ids))
    if shutil.which("k3s"):
        resources = "deploy,sts,ds,svc,cronjob,cm,ingress,pvc,pv,networkpolicy"
        live = read("k3s", "kubectl", "get", resources, "-A", "-o", "json")
        for item in live["items"]:
            item.pop("status", None)
            item["metadata"].pop("managedFields", None)
        save("workloads.json", live)


def collect(root, out):
    paths = [
        "etc/apt", "etc/systemd/system", "etc/fstab", "etc/netplan",
        "opt/guardbloc", "opt/homebloc", "opt/streambloc",
        "var/lib/guardbloc/conf", "var/lib/homebloc/config",
        "var/lib/rancher/k3s/server/token",
    ]
    for optional in (
        "etc/rancher", "etc/docker", "etc/hosts", "etc/hostname", "etc/sysctl.conf",
        "etc/sysctl.d", "etc/ssh/sshd_config", "etc/ssh/sshd_config.d", "etc/cron.d",
        "usr/share/keyrings", "var/lib/rancher/k3s/server/tls",
        "var/lib/rancher/k3s/server/cred", "var/lib/guardbloc/work/data/filters",
        "var/lib/guardbloc/work/data/leases.json",
    ):
        if (root / optional).exists():
            paths.append(optional)
    volumes = list((root / "var/lib/rancher/k3s/storage").glob("*_dropbloc_nextcloud-nextcloud"))
    if len(volumes) != 1 or not (volumes[0] / "config/config.php").is_file():
        raise RuntimeError("Expected exactly one Nextcloud application volume")
    for name in ("config", "custom_apps", "themes"):
        folder = volumes[0] / name
        if folder.is_dir():
            paths.append(str(folder.relative_to(root)))
    data = root / "mnt/dropbloc/nextcloud-data/data"
    for folder, names in (
        (data, (".ncdata", ".ocdata", ".htaccess", "index.html")),
        (volumes[0] / "html", (".htaccess", ".user.ini")),
    ):
        for name in names:
            file = folder / name
            if file.is_file() and not file.is_symlink():
                paths.append(str(file.relative_to(root)))
    for appdata in data.glob("appdata_*"):
        if appdata.is_symlink() or not appdata.is_dir():
            continue
        for name in ("theming", "identityproof", "dav"):
            folder = appdata / name
            if folder.is_dir() and not folder.is_symlink():
                paths.append(str(folder.relative_to(root)))
    media = {}
    for folder in (root / "mnt/dropbloc/streambloc").glob("*/config"):
        paths.append(str(folder.relative_to(root)))

        for candidate in folder.rglob("*"):
            if candidate.suffix not in (".db", ".sqlite", ".sqlite3") or candidate.is_symlink():
                continue
            if not candidate.is_file() or {"cache", "logs", "backups"} & set(candidate.parts):
                continue
            with candidate.open("rb") as stream:
                if stream.read(16) == b"SQLite format 3\x00":
                    media[str(candidate.relative_to(root))] = candidate

    def selected(info):
        if any(info.name.removesuffix(suffix) in media for suffix in ("", "-wal", "-shm", "-journal")):
            return None
        if Path(info.name).name.startswith("home-assistant_v2.db"):
            return None
        if {".cache", "cache", "logs", "transcodes", "backups"} & set(Path(info.name).parts):
            return None
        return info

    with tarfile.open(out / "settings.tar.gz", "w:gz", compresslevel=1) as tar:
        for path in paths:
            tar.add(root / path, arcname=path, filter=selected)
        for name, source in media.items():
            with tempfile.TemporaryDirectory(dir=out) as work:
                target = Path(work) / "copy.db"
                copy_db(source, target)
                info = tar.gettarinfo(str(source), arcname=name)
                info.size = target.stat().st_size
                with target.open("rb") as stream:
                    tar.addfile(info, stream)
    dbs = out / "databases"
    dbs.mkdir()
    for path in ("var/lib/rancher/k3s/server/db/state.db",
                 "var/lib/homebloc/config/home-assistant_v2.db",
                 "mnt/dropbloc/nextcloud-data/data/nextcloud.db"):
        copy_db(root / path, dbs / Path(path).name)
    if root == Path("/"):
        runtime(out)
    with (out / "SHA256SUMS").open("w") as manifest:
        for file in [out / "settings.tar.gz", *sorted(dbs.iterdir()), *sorted(out.glob("*.json"))]:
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
