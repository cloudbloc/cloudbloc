# Configuration recovery drill

This example covers a single K3s node with SQLite, Nextcloud with SQLite and Home Assistant. It excludes Nextcloud user files. A database may contain private metadata and references to missing files. Keep the entire snapshot encrypted on independent storage and keep recovery keys separately. Never commit snapshots or command output.

## Prepare the snapshot

1. Record versions and image digests. Save service definitions, mount mappings, permissions, secrets and application settings privately.
2. Pause writers and scheduled jobs during the capture. Follow the [K3s backup guide](https://docs.k3s.io/datastore/backup-restore) and [Nextcloud backup guide](https://docs.nextcloud.com/server/stable/admin_manual/maintenance/backup.html). For configuration recovery collect Nextcloud config, compatible custom apps and themes. Keep the data volume separate.
3. Create settings.tar.gz with root-relative paths including var/lib/rancher/k3s/server/token and the application volume containing config/config.php. Use SQLite backup copies with no pending WAL transactions in databases/state.db, databases/nextcloud.db and databases/home-assistant_v2.db.
4. From the snapshot directory run `sha256sum settings.tar.gz databases/*.db > SHA256SUMS`. Resume writers and verify service availability. Keep an independently protected copy of the manifest.
5. From the repo root run `python3 scripts/edge/verify-recovery.py SNAPSHOT_DIRECTORY` on a trusted copy. Checks detect corruption and missing components. They cannot authenticate the manifest or prove that applications will start.

## Rehearse in isolation

- Use a disposable VM with separate networking. Disable outbound tunnels, scheduled jobs, notifications and physical device control.
- Recreate compatible versions and mounts. Inspect the archive in an empty private directory. Restore selected files with their original ownership. Restore the matching K3s token and database with K3s stopped. Reconcile persistent volumes before enabling workloads.
- With intact Nextcloud storage, use a cloned data volume and matching database and settings. Verify login and sample file access. If the data volume was lost, initialize a fresh instance and selectively reapply reviewed settings. Do not attach stale file metadata to empty storage. Uploaded media cannot be recovered from this snapshot.
- Check node readiness, DNS, application login and automation configuration. Record elapsed recovery time and missing dependencies privately. Repeat after version changes. Keep the previous working snapshot until the drill passes.
