# Private Searchbloc with off-cluster recovery

For a **new single-writer** Meilisearch service on an existing Kubernetes
cluster. Updates use Recreate and interrupt search. Choose this profile when
you can tolerate downtime and potentially a day or more of lost writes.
Use a replicated service for higher availability.

The profile composes the [standalone module](../). Existing callers keep
their resource addresses. Switching an existing source to this profile changes
addresses and storage ownership. Use a separate state and rehearse recovery
before moving clients. The Cloudbloc CLI renders the standalone target.
This opt-in profile uses ordinary Terraform.

## Deploy with existing infrastructure

Use the [combined example](../../../../../examples/edge/searchbloc/production/)
for a new bucket. For a dedicated existing bucket, call this module from a
Terraform root with a configured Kubernetes provider.

```hcl
module "index" {
  source     = "./blocs/searchbloc/terraform/kubernetes/production"
  namespace  = "catalog"
  name       = "products"
  image      = var.meilisearch_digest
  key_secret = "index-key"
  clients    = [{ namespace = "store", app = "api" }]
  archive = {
    bucket          = var.archive_bucket
    image           = var.cloud_cli_digest
    service_account = "exporter"
  }
}
```

| Dependency | Check before rollout |
| --- | --- |
| Cluster | Kubernetes 1.27+ with enforced ingress and egress NetworkPolicy, namespace and DNS. |
| Clients | Only trusted principals can set allowed pod labels or create pods in allowed namespaces. |
| Database | Existing Secret with a strong `MEILI_MASTER_KEY`, pinned compatible image, restricted client API keys and independent key recovery. |
| Storage | Default StorageClass or `storage.class`, UID and GID 10001, fsGroup support and sufficient space for a full working copy. |
| Writer | An existing workload service account with GCS access or a separate Secret reference. Use a dedicated bucket and one create-only identity. |
| Export image | Pin a Google Cloud CLI image with /bin/sh and GNU coreutils. Check it runs as UID 10001 with only /tmp writable. |

### Access

Use `module.index.endpoint` in-cluster. Each peer matches a namespace **and**
an `app.kubernetes.io/name` label on TCP 7700. For Appbloc set
`labels = { "app.kubernetes.io/name" = "api" }`. Check every pod receiving
that label, including workers. The endpoint uses HTTP. Supply transport
encryption through your existing mesh when needed. No public ingress is created.

The search policy grants no outbound traffic. External embedding services
require a separate egress design. [Kubernetes policies are additive](https://kubernetes.io/docs/concepts/services-networking/network-policies/).
Check overlapping grants and node-level access. Test an allowed pod, a wrong
namespace and a wrong label from real workloads. Port forwarding cannot verify
isolation. Give the exporter access to DNS, identity and GCS through your cluster
egress controls. The search policy does not select the exporter.

### Storage and exports

By default the profile requests two protected 10 GiB ReadWriteOnce claims.
Set `claims = { data = "index-data", snapshots = "index-copies" }` to supply
both yourself on first deployment. Dedicate both to this instance. The exporter
shares the snapshot claim read-only on the writer's node. ReadWriteOncePod
does not support this pattern. Check cluster capacity and storage driver
behavior. Never share a data PVC between writers or switch claim ownership
through a routine update. Removing the module also removes Terraform's
`prevent_destroy` protection. Review reclaim policies separately.

Use workload identity where available. Alternatively replace `service_account`
with `credentials_secret = "writer-key"`, referencing a dedicated Secret
with a single `credentials.json` field. Keep credential contents outside
Terraform. Limit other grants on the writer and use a separate recovery reader.

[Meilisearch](https://www.meilisearch.com/docs/resources/self_hosting/configuration/reference)
writes a snapshot every six hours. At 03:15 UTC the exporter checks for exactly
one nonempty, regular `.snapshot` file up to 12 hours old. It copies that file
to scratch, rejects a changing source and uploads to the bucket root with a
[create-only request](https://docs.cloud.google.com/storage/docs/request-preconditions).
Parallel composite uploads are disabled to reduce [required permissions](https://docs.cloud.google.com/storage/docs/access-control/iam-gcloud).
Protect the archive as database contents. Preserve the object name, SHA-256,
deployment digest and time independently of the bucket and cluster.

The first job can precede the first snapshot. Confirm an export and restore
before accepting writes you cannot rebuild. With successful daily exports,
a snapshot can be roughly 36 hours old just before the next export. Delays
and failures extend that window. Use an upstream replay log for tighter goals.

Default `archive.max_snapshot_mib` is 1024. Larger exports fail. The job
requests this limit plus 256 MiB of ephemeral storage. At one full-size
upload per day, the example's 14 days plus seven soft-delete days represent
roughly 21 GiB in GCS. Use `capacity` to size your plan, then price local
volumes, compute, GCS storage, operations and transfers separately. Retries,
manual runs and lifecycle delays can increase occupancy.

### Verify and monitor

1. Review the Terraform plan. After approval and rollout, repeat the plan
   and check for zero changes. Confirm health, reject anonymous index reads
   and run a known query with a scoped key. Exercise both sides of the policy.
2. Pass `health_url` to Obsbloc's `probe_targets` with its probe image
   enabled. Allow its namespace and `app = "obsbloc"` in `clients`.
3. Export `prometheus_rules` from the root, run
   `terraform output -raw prometheus_rules > search.rules.yml` and
   `promtool check rules search.rules.yml`. Install it in your Prometheus.
   Verify kube-state-metrics for Deployments and [CronJobs](https://github.com/kubernetes/kube-state-metrics/blob/main/docs/metrics/workload/cronjob-metrics.md),
   kubelet volume statistics for both PVCs, and delivery to an operator.
   Alerts cover unavailable replicas, no successful export for 30 hours
   and less than 15% free capacity. Missing PVC statistics need separate
   scrape monitoring. Check bucket freshness independently of cluster health.

### Recovery drill and upgrades

1. Use a separate reader on a trusted Linux runner in an empty private
   directory. Select the exact object name from the independent export log.
   Run `BUCKET="$bucket" sh "$profile/archive.sh" download "$object"` with
   `profile` pointing at this directory. The command checks the digest
   embedded in the name before publishing `restore.snapshot` without
   overwriting. The checksum alone cannot authenticate the source.
2. Stage that file on a dedicated import PVC. Recheck the digest there.
   Ensure UID 10001 can read the file. Use an isolated namespace and new
   state, matching Secret and original image digest, with only a test
   client allowed. Set `name = "products-recovery"` and
   `restore_claim = "verified-import"` using the actual import claim.
   Omit `claims`. Review the new PVCs, confirm empty data storage and reject
   any replacement. Terraform cannot prove the contents of a volume.
3. Start that separate instance after review. The import mount is read-only
   and exports are suspended. Check document counts, representative queries
   and authorization. With a synthetic drill you can use the existing
   [demo smoke check](../../../../../examples/edge/searchbloc/) without
   `--seed` if the sample documents were present in the archive.
4. Remove `restore_claim` before further restarts. Use a separate destination
   for drill exports. Review the rollout, confirm the data survives, inspect
   a fresh export, repeat the plan and record recovery time. Reconcile any
   intervening writes before switching clients. Leave the source intact.
5. Before an upgrade, test the new digest against a recovered copy. Check the
   supported migration path and use a dump when required. Reject unexpected
   changes to IAM, networking or storage. For rollback, use a verified copy
   with the prior digest. Avoid opening migrated storage with an older binary.
