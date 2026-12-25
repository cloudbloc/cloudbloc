#!/bin/bash
set -euo pipefail
cd "${CLOUDBLOC_CONFIG_DIR:-$PWD}"
version=$(sed -n 's/^K3S=//p' cluster.lock)
hash=$(sed -n 's/^K3S_SHA256=//p' cluster.lock)
[[ $version =~ ^v[0-9]+\.[0-9]+\.[0-9]+\+k3s[0-9]+$ && $hash =~ ^[0-9a-f]{64}$ && $(uname -m) == x86_64 ]]
dir=$(mktemp -d)
echo "Staging in $dir"
curl --proto '=https' --proto-redir '=https' -fsSL "https://github.com/k3s-io/k3s/releases/download/$version/k3s" -o "$dir/k3s"
printf '%s  %s\n' "$hash" "$dir/k3s" | sha256sum -c -
