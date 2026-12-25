#!/bin/bash
set -euo pipefail
script=$(realpath "$0")
cd "${CLOUDBLOC_CONFIG_DIR:-$PWD}"
export CLOUDBLOC_CONFIG_DIR="$PWD"
source /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 22.04 && $(dpkg --print-architecture) == amd64 ]]
[[ -s packages.lock ]]
mapfile -t packages < packages.lock
for spec in "${packages[@]}"; do
    [[ $spec =~ ^[a-z0-9][a-z0-9.+-]*=[a-zA-Z0-9.:+~-]+$ ]] || exit 2
done
case ${1:-check} in
 check)
    failed=0
    for spec in "${packages[@]}"; do
        actual=$(dpkg-query -W -f='${Status}=${Version}' "${spec%%=*}" 2>/dev/null || true)
        if [[ $actual != "install ok installed=${spec#*=}" ]]; then
            echo "Expected $spec, found $actual"
            failed=1
        fi
    done
    exit "$failed" ;;
 plan) apt-get --simulate --no-remove install "${packages[@]}" ;;
 apply) apt-get --no-remove install "${packages[@]}"
        bash "$script" check ;;
 *) exit 2 ;;
esac
