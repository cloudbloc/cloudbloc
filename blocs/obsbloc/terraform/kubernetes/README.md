# Obsbloc on Kubernetes

Run Grafana and Prometheus together in one pod on an existing cluster.
Only Grafana has a Service (ClusterIP, port 3000). No cloud provider, ingress,
cluster discovery or RBAC is required. See the [example](../../../../examples/edge/obsbloc/).

```hcl
module "obsbloc" {
  source       = "./blocs/obsbloc/terraform/kubernetes"
  namespace    = "monitoring"
  admin_secret = "grafana-login"
  images       = var.images
}
```

Provide digest-pinned `grafana` and `prometheus` images and an existing
Secret with an `admin-password` key. Restart the pod after rotating that Secret.
Use trusted targets only. Target names are visible in the ConfigMap and dashboard.

- Set `scrape_targets` to a list of host:port pairs serving /metrics.
- Supply both `images.probe` (blackbox exporter) and `probe_targets` for
  HTTP checks. Redirects are disabled. A failed probe or scrape for two
  minutes fires TargetUnavailable.
- Optional `images.alertmanager` enables local alert routing with no outbound
  notifications. Configure notification delivery separately before relying on it.

This single replica restarts on config changes. Grafana edits and alert state
are temporary. Prometheus uses a 1 GiB emptyDir unless you supply an existing
writable PVC name in `metrics_claim`. Retention defaults to 24 hours and
512 MB of blocks. Allow additional space for the WAL and head chunks.
Use port forwarding or provide your own authenticated TLS ingress.
