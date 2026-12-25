#!/usr/bin/env bash
# Run with sudo on a Debian-based Docker and K3s node.
# Pass required container names as arguments to catch missing containers.
set -uo pipefail
failures=0
check() {
    local label=$1
    shift
    if "$@"; then
        printf 'OK  %s\n' "$label"
    else
        printf 'FAIL  %s\n' "$label" >&2
        failures=$((failures + 1))
    fi
}
clean_packages() {
    local audit
    audit=$(dpkg --audit) || return 1
    [[ -z $audit ]] || { echo "$audit"; return 1; }
}
container_ready() {
    local state
    state=$(docker inspect --type container --format '{{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$1") || return 1
    [[ $state == 'running healthy' || $state == 'running none' ]]
}
check 'package consistency' clean_packages
check 'system services' systemctl is-system-running
for unit in docker k3s tailscaled ssh; do
    check "$unit active" systemctl is-active --quiet "$unit"
    check "$unit enabled" systemctl is-enabled --quiet "$unit"
done
check 'DNS resolution' getent hosts example.com >/dev/null
check 'K3s nodes ready' k3s kubectl wait --for=condition=Ready nodes --all --timeout=30s
check 'Docker daemon' docker info --format '{{.ServerVersion}}'
for name in "$@"; do
    check "$name running and healthy when probed" container_ready "$name"
done
printf 'Running kernel %s\n' "$(uname -r)"
if [[ -e /run/reboot-required ]]; then echo 'Reboot pending'; fi
exit "$((failures != 0))"
