import os
from pathlib import Path
import sqlite3
import subprocess
import tarfile
import tempfile
from snapshot import backup

with tempfile.TemporaryDirectory() as temp:
    base = Path(temp)
    root = base / "fixture"
    for name in ("etc/apt", "etc/systemd/system", "etc/netplan", "var/lib/guardbloc/conf",
                 "opt/homebloc", "opt/guardbloc", "opt/streambloc"):
        (root / name).mkdir(parents=True)
    for name in ("etc/fstab", "var/lib/rancher/k3s/server/token",
                 "var/lib/rancher/k3s/storage/pvc_dropbloc_nextcloud-nextcloud/config/config.php",
                 "mnt/dropbloc/nextcloud-data/data/files/private.mp4"):
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("fixture")
    for name in ("var/lib/rancher/k3s/server/db/state.db", "var/lib/homebloc/config/home-assistant_v2.db",
                 "mnt/dropbloc/nextcloud-data/data/nextcloud.db"):
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(file)
        conn.execute("create table sample(id integer)")
        conn.close()
    (base / "key").write_text(os.urandom(32).hex())
    os.environ.update(RESTIC_REPOSITORY=str(base / "repo"), RESTIC_PASSWORD_FILE=str(base / "key"),
                      RESTIC_CACHE_DIR=str(base / "cache"))
    subprocess.run(["restic", "init"], check=True)
    backup(root)
    restore = base / "restore"
    subprocess.run(["restic", "restore", "latest", "--target", restore], check=True)
    subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=restore, check=True)
    with tarfile.open(restore / "settings.tar.gz") as archive:
        names = archive.getnames()
        assert any(n.endswith("config/config.php") for n in names)
        assert not any("nextcloud-data" in n for n in names)
    subprocess.run(["python3", str(Path(__file__).resolve().parents[1] / "verify-recovery.py"),
                    str(restore)], check=True)
