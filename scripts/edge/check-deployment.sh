#!/usr/bin/env bash
# Compare a trusted configuration checkout with the selected local host.
set -euo pipefail
edge=$(cd "$(dirname "$0")" && pwd)
cd "${CLOUDBLOC_CONFIG_DIR:-$PWD}"
export CLOUDBLOC_CONFIG_DIR="$PWD"
failed=0
check() {
    local label=$1
    shift
    if "$@" >/dev/null; then
        echo "OK  $label"
    else
        echo "CHECK  $label" >&2
        failed=1
    fi
}
check packages bash "$edge/provision.sh" check
check 'K3s checksum' sha256sum --check --status <<<"$(sed -n 's/^K3S_SHA256=//p' cluster.lock)  /usr/local/bin/k3s"
for project in guardbloc homebloc streambloc; do
    check "$project overlay" cmp -s "compose/$project.yml" "${CLOUDBLOC_COMPOSE_ROOT:-/opt}/$project/docker-compose.override.yml"
    images=$(bash "$edge/render.sh" "$project")
    [[ -n $images ]]
    running=$(docker ps --filter "label=com.docker.compose.project=$project" --format '{{.ID}}')
    ids=()
    for id in $running; do ids+=("$(docker inspect --format '{{.Image}}' "$id")"); done
    expected=()
    while read -r image; do expected+=("$(docker image inspect --format '{{.Id}}' "$image")"); done <<<"$images"
    check "$project running image set" cmp -s <(printf '%s\n' "${ids[@]}" | sort) <(printf '%s\n' "${expected[@]}" | sort)
done
check 'snapshot program' cmp -s "$edge/backup/snapshot.py" /usr/local/lib/homelab/snapshot.py
check 'backup schedule' systemctl is-active --quiet homelab-config.timer
check 'last backup service result' test "$(systemctl show homelab-config.service -p Result --value)" = success
check 'cluster inputs' bash "$edge/render.sh" cluster
while read -r ns kind name container repo extra; do
    [[ -z $ns || $ns == '#'* ]] && continue
    spec=.spec.template.spec
    if [[ $kind == cronjob ]]; then spec=.spec.jobTemplate.spec.template.spec; fi
    ref=$(k3s kubectl --request-timeout=10s -n "$ns" get "$kind" "$name" -o "jsonpath={${spec}.containers[?(@.name==\"$container\")].image}")
    expected=$(grep -F "/$repo:" images.lock)
    check "$kind/$name image reference" test "$ref" = "$expected"
done < targets.txt
exit "$failed"
