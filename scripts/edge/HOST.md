# Ubuntu host

Use a reviewed checkout on Ubuntu 22.04 amd64. Restore the signed Docker, HashiCorp and Tailscale APT sources and their scoped public keyrings from the private configuration backup or configure them from vendor instructions. Refresh indexes with sudo apt-get update. An unavailable version requires a reviewed lock change or a retained package archive.

From your private configuration directory run bash "$EDGE/provision.sh" check, then bash "$EDGE/provision.sh" plan. Review package changes. With console access and a maintenance window run sudo bash "$EDGE/provision.sh" apply. Docker and remote connections may restart. No reboot is performed. Confirm DNS, remote access and container health. Keep normal Ubuntu security updates enabled. The lock checks drift without installing APT holds.

For recovery keep a private copy of service definitions, repository keys and packages. This script assumes a provisioned OS and never joins a tailnet. Reauthenticate separately when rebuilding.
