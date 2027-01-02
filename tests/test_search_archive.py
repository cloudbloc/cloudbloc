"""Exercise the CronJob entrypoint and recovery path without cloud credentials."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "blocs/searchbloc/terraform/kubernetes/production/archive.sh"

# Accept only the intended bucket, upload precondition and single-object download.
GCLOUD = """#!/bin/sh
set -eu
test "$1 $2" = "storage cp"
case "$3" in
  --if-generation-match=0)
    test "$5" = gs://synthetic-archive/
    ln "$4" "objects/$(basename "$4")" ;;
  gs://synthetic-archive/*)
    cp "objects/${3##*/}" "$4" ;;
  *) exit 2 ;;
esac
"""


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.objects = self.root / "objects"
        self.objects.mkdir()
        self.source = self.root / "data.ms.snapshot"
        self.source.write_bytes(b"synthetic database")
        self.restored = self.root / "restore.snapshot"
        self.executable("gcloud", GCLOUD)

    def executable(self, name: str, source: str) -> None:
        target = self.root / name
        target.write_text(source)
        target.chmod(0o700)

    def invoke(self, *args: str, success: bool = True) -> None:
        result = subprocess.run(
            ["/bin/sh", "-eu", "-c", SCRIPT.read_text(), "archive", *args],
            env=dict(PATH=f"{self.root}:/usr/bin:/bin", BUCKET="synthetic-archive",
                     INSTANCE="catalog-index", TMPDIR=str(self.root),
                     SNAPSHOT_DIR=str(self.root), MAX_MIB="1"),
            cwd=self.root, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode == 0, success, result.stderr)

    def test_roundtrip_and_no_overwrite(self):
        self.invoke("upload")
        (archive,) = self.objects.iterdir()
        self.assertRegex(archive.name, r"^catalog-index-\d{8}-[a-f0-9]{64}\.snapshot$")
        self.invoke("download", archive.name)
        self.assertEqual(self.restored.read_bytes(), self.source.read_bytes())
        self.restored.write_bytes(b"keep")
        self.invoke("download", archive.name, success=False)
        self.assertEqual(self.restored.read_bytes(), b"keep")

    def test_corrupt_download_is_never_published(self):
        self.invoke("upload")
        (archive,) = self.objects.iterdir()
        archive.write_bytes(b"corrupt")
        self.invoke("download", archive.name, success=False)
        self.invoke("download", "../" + archive.name, success=False)
        self.assertFalse(self.restored.exists())
        self.assertFalse(list(self.root.glob(".restore.*")))

    def test_reject_ambiguous_or_invalid_input(self):
        self.source.write_bytes(b"second")
        os.utime(self.source, (1, 1))
        self.invoke("upload", success=False)
        self.source.write_bytes(b"")
        self.invoke("upload", success=False)
        self.source.write_bytes(b"x" * 1048577)
        self.invoke("upload", success=False)
        self.source.write_bytes(b"new")
        other = self.root / "other.snapshot"
        other.write_bytes(b"extra")
        self.invoke("upload", success=False)
        self.source.unlink()
        other.rename(self.root / "payload")
        self.invoke("upload", success=False)
        self.source.symlink_to(self.root / "payload")
        self.invoke("upload", success=False)
        self.assertFalse(list(self.objects.iterdir()))

    def test_source_changes_during_copy(self):
        self.executable("cp", '#!/bin/sh\n/bin/cp "$@" && echo changed >> "$2"\n')
        self.invoke("upload", success=False)
        self.assertFalse(list(self.objects.iterdir()))

    def test_storage_error_fails_job(self):
        self.executable("gcloud", "#!/bin/sh\nexit 1\n")
        self.invoke("upload", success=False)
        self.assertFalse(list(self.objects.iterdir()))


if __name__ == "__main__":
    unittest.main()
