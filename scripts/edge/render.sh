#!/bin/bash
set -euo pipefail
cd "${CLOUDBLOC_CONFIG_DIR:-$PWD}"
case ${1:-} in
 guardbloc|homebloc|streambloc)
    project=$1
    args=(-p "$project" -f "${CLOUDBLOC_COMPOSE_ROOT:-/opt}/$project/docker-compose.yml")
    if [[ $project == streambloc ]]; then
        args+=(-f "${CLOUDBLOC_COMPOSE_ROOT:-/opt}/$project/docker-compose.hwaccel.yml")
    fi
    args+=(-f "$PWD/compose/$project.yml")
    case ${2:-plan} in
      plan) docker compose "${args[@]}" config --images ;;
      apply) docker compose "${args[@]}" up -d ;;
      *) exit 2 ;;
    esac ;;
 cluster)
    # Generate strategic merge patches for review. No cluster credentials required.
    [[ -s targets.txt && -s images.lock ]]
    while read -r ns kind object container repo extra; do
        [[ -z $ns || $ns == '#'* ]] && continue
        [[ -z $extra && ( $kind == deployment || $kind == cronjob ) ]]
        for field in "$ns" "$object" "$container" "$repo"; do
            [[ $field =~ ^[a-z0-9][a-z0-9.-]*$ ]] || exit 2
        done
        image=$(grep -F "/$repo:" images.lock)
        [[ $image =~ ^[A-Za-z0-9._:/-]+@sha256:[0-9a-f]{64}$ ]]
        patch=$(printf '{"spec":{"template":{"spec":{"containers":[{"name":"%s","image":"%s"}]}}}}' "$container" "$image")
        if [[ $kind == cronjob ]]; then patch='{"spec":{"jobTemplate":'"$patch"'}}'; fi
        printf 'kubectl -n %q patch %q --type=strategic --dry-run=server -p %q\n' "$ns" "$kind/$object" "$patch"
    done < targets.txt
    ;;
 *) exit 2 ;;
esac
