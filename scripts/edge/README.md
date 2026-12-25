# Edge operations

Use a reviewed Cloudbloc checkout and a separate private directory of deployment settings. Run the following commands from the repository root. Substitute your configuration directory.

    export EDGE="$PWD/scripts/edge"
    cd /path/to/private/config
    bash "$EDGE/provision.sh" check
    bash "$EDGE/provision.sh" plan
    bash "$EDGE/render.sh" homebloc
    bash "$EDGE/render.sh" cluster
    sudo bash "$EDGE/check-deployment.sh"

The current directory supplies the inputs unless CLOUDBLOC_CONFIG_DIR is set. CLOUDBLOC_COMPOSE_ROOT defaults to /opt. The comparison requires local Docker, K3s and systemd access. Only use trusted configuration files. A Compose overlay can specify host mounts.

| Input | Contents |
| --- | --- |
| packages.lock | One Debian package=version per line |
| cluster.lock | K3S=vX.Y.Z+k3sN and K3S_SHA256=hex on separate lines |
| compose/PROJECT.yml | Digest overrides for guardbloc, homebloc and streambloc |
| images.lock | One full registry/repository:tag@sha256:digest per line |
| targets.txt | Namespace, kind, workload, container and unique repository basename separated by spaces |

For example, a target line could be `example deployment frontend web nginx`. Use deployment or cronjob. Include each matching image once. The cluster renderer prints shell-escaped server dry runs for review. It never applies patches. The deployment check compares Kubernetes specifications literally, so a tag without a digest counts as a difference even when the current pod runs the expected image. It also compares Compose image sets, package versions, the K3s binary, backup script and timer. Validate backup age and restore contents separately.

Only the explicit apply arguments to provision.sh and the Compose renderer change the host. stage-k3s.sh downloads and verifies an amd64 binary in temporary storage. Review [host prerequisites](HOST.md) and [upgrade steps](UPGRADE.md) first.

## Recovery

- [Settings backups](backup/README.md) target the standard Cloudbloc layout with local SQLite and a mounted data disk. Check the paths before installing.
- [Recovery drill](RECOVERY.md) covers an isolated restore.
- [Optional remote startup](boot/README.md) requires a paired user account.
- Run `python3 -B "$EDGE/backup/test.py"` with Restic installed for a disposable round trip.

Keep actual host mappings, credentials, state and recovery archives out of public repositories.
