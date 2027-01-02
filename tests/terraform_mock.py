"""Run isolated provider mocks from a Terraform plugin directory."""

import json
import os
import subprocess
from pathlib import Path


def plans(root: Path, mirror: Path | None = None) -> dict:
    """Run a mock suite from an initialized root, or initialize from a local mirror."""
    environment = dict(PATH=os.environ["PATH"], HOME=str(root), CHECKPOINT_DISABLE="1",
                       GOOGLE_APPLICATION_CREDENTIALS=str(root / "absent"), GCE_METADATA_HOST="127.0.0.1:1")
    if mirror is not None:
        subprocess.run(["terraform", "init", "-backend=false", "-input=false", f"-plugin-dir={mirror.resolve()}"],
                       cwd=root, env=environment, check=True, stdout=subprocess.DEVNULL)
    result = subprocess.run(["terraform", "test", "-json", "-verbose"], cwd=root, env=environment,
                            text=True, stdout=subprocess.PIPE)
    reports = {}
    for line in result.stdout.splitlines():
        event = json.loads(line)
        if event["type"] == "diagnostic":
            print(event["diagnostic"]["summary"], event["diagnostic"]["detail"])
        if event["type"] == "test_plan":
            name = event["@testrun"]
            reports[name] = event["test_plan"]
    result.check_returncode()
    return reports
