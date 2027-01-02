# Try Obsbloc on an existing Kubernetes cluster

Use a disposable context and a new namespace. The following commands assume
Bash, kubectl, OpenSSL, Docker Buildx and Terraform. Save the generated password
securely before using it. Keep credentials out of Terraform inputs.

```bash
cd examples/edge/obsbloc
export TF_VAR_context="$(kubectl config current-context)"
echo "$TF_VAR_context"  # verify this is the intended cluster before continuing
kubectl --context "$TF_VAR_context" create namespace obsbloc-demo
openssl rand -hex 24 | tr -d '\n' | kubectl --context "$TF_VAR_context" -n obsbloc-demo create secret generic obsbloc-admin --from-file=admin-password=/dev/stdin

pin() {
  local digest
  digest=$(docker buildx imagetools inspect "$1" --format '{{.Manifest.Digest}}') || return 1
  printf '%s@%s' "${1%:*}" "$digest"
}
export TF_VAR_images="$(printf '{"grafana":"%s","prometheus":"%s"}' "$(pin grafana/grafana:13.4.1)" "$(pin prom/prometheus:v3.17.0)")"
terraform init
terraform plan -out=demo.tfplan
terraform apply demo.tfplan
kubectl --context "$TF_VAR_context" -n obsbloc-demo port-forward service/obsbloc 13000:3000
```

Open http://127.0.0.1:13000 as admin. Retrieve the password from the
obsbloc-admin Secret using your secure clipboard tool. The initial dashboard
shows Prometheus self-monitoring. Allow two scrape intervals for rates.

To monitor [Searchbloc](../searchbloc/) as well, add a digest-pinned
`prom/blackbox-exporter` image as `probe` in the images map and set
`TF_VAR_probe_targets='["http://searchbloc.searchbloc-demo.svc:7700/health"]'`
before planning. Verify the service name and namespace first.

Review [storage and alert limitations](../../../blocs/obsbloc/terraform/kubernetes/).
For cleanup, review a destroy plan in this directory. The namespace, Secret
and any external PVC remain yours to manage.
