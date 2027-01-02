#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
python3 tests/catalog.py > "$work/modules"
python3 tests/terraform_layout.py
python3 -B tests/test_runtime_contracts.py
python3 -B -m unittest discover -s scripts/migrations
python3 tests/public_inputs.py
python3 tests/image_defaults.py
python3 -B -m unittest discover -s examples/edge/searchbloc
python3 -B tests/test_search_archive.py
terraform fmt -check -recursive
# Preserve relative module paths for profiles that compose an existing target.
git ls-files -z -- blocs modules examples foundations |
  git checkout-index -z --stdin --prefix="$work/checkout/"
while read -r module; do
  echo "Checking $module"
  target="$work/checkout/$module"
  terraform -chdir="$target" init -backend=false -input=false -no-color >/dev/null
  terraform -chdir="$target" validate -no-color
  if [[ "$module" == blocs/appbloc/terraform/cloud-run ]]; then
    python3 -B tests/service_upgrade.py "$target/.terraform/providers"
  elif [[ "$module" == blocs/obsbloc/terraform/kubernetes || "$module" == blocs/searchbloc/terraform/kubernetes ]]; then
    python3 -B tests/kubernetes_upgrade.py "$module" "$target/.terraform/providers"
  fi
  if [[ -f "$module/tests/promotion.tftest.hcl" ]]; then
    cp examples/appbloc/workload.json "$target/workload.tfvars.json"
    terraform -chdir="$target" test -var-file=workload.tfvars.json -no-color
  elif [[ -d "$module/tests" ]]; then
    terraform -chdir="$target" test -no-color
  fi
done < "$work/modules"

production="$work/checkout/examples/edge/searchbloc/production"
terraform -chdir="$production" init -backend=false -input=false -no-color >/dev/null
terraform -chdir="$production" validate -no-color
python3 -B tests/search_upgrade.py "$production"

python3 tests/validate_roots.py
bootstrap="$work/agentbloc-bootstrap"
mkdir "$bootstrap"
cp -r blocs/agentbloc/bootstrap/cloudflare/. "$bootstrap/"
terraform -chdir="$bootstrap" init -backend=false -input=false -no-color >/dev/null
terraform -chdir="$bootstrap" validate -no-color
terraform -chdir="$bootstrap" test -no-color
python3 -B -m unittest discover -s blocs/agentbloc/cli
