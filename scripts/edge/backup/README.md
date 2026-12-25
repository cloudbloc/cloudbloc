# Configuration backup

This is an online settings snapshot with individual SQLite backups. It omits Nextcloud uploads, media libraries and system images. Metadata and secrets remain sensitive. Other service files are captured live and can change during collection. Take a separate quiesced snapshot before upgrades. Restore the database only with matching file storage. If storage was lost, initialize a clean instance and selectively restore configuration.

Install Restic and Python 3. Run python3 -B test.py for a disposable encrypted backup and restore. Configure a dedicated independent Restic repository and initialize it once. Escrow the password separately. Put RESTIC_REPOSITORY and RESTIC_PASSWORD_FILE in root-only /etc/homelab-backup.env and protect the password file with mode 0600. For a mounted destination add a RequiresMountsFor directive for that mount in a service override.

The included mount guard requires /mnt/dropbloc to be mounted. Check the source paths and repository mount before installation. From this directory run these commands as root after review.

    install -Dm700 snapshot.py /usr/local/lib/homelab/snapshot.py
    install -m644 homelab-config.service homelab-config.timer /etc/systemd/system/
    install -Dm644 mount.conf /etc/systemd/system/homelab-config.service.d/mount.conf
    systemctl daemon-reload
    systemctl start homelab-config.service
    journalctl -u homelab-config.service
    systemctl enable --now homelab-config.timer

Check for a successful run before enabling the timer. Monitor snapshots and disk space. Retention covers seven daily, four weekly and six monthly snapshots for this host and tag. Run restic prune separately after checking repository integrity. Keep the repository outside the archived paths.

For a drill load the same Restic environment in a protected shell, list restic snapshots, restore a chosen ID with restic restore ID --target EMPTY_PRIVATE_DIRECTORY and run sha256sum -c SHA256SUMS there. Validate with the cloudbloc recovery verifier. Test on an isolated host before putting restored services online. Never extract over live services.

On the live host the collector records running Docker definitions, selected Kubernetes objects, Tailscale Serve and selected preferences when their CLIs are installed. Inspect these sensitive JSON files offline. They may include credentials and generated object fields. Reconcile them with deployment sources before applying changes. Reauthenticate the VPN separately. Container images and offsite replication require separate steps. Select the homelab-config tag when the repository contains other backup types.
