# Private Searchbloc with a new backup bucket

This Terraform root combines the [Kubernetes profile](../../../../blocs/searchbloc/terraform/kubernetes/production/)
and a [dedicated Google Cloud Storage bucket](../../../../modules/gcp/backup-bucket/).
Use a new state and an unused instance name on an existing cluster. An apply creates
billable storage. For an existing bucket or PVCs, call the profile directly.

## Try the example offline

From this directory in a clean checkout with Terraform 1.9+ run

```sh
terraform init -backend=false
terraform validate
terraform test
```

Initialization downloads providers. The tests mock both providers, including the
in-memory apply. CI checks the initial eight resources, a no-change replay and
a change limited to the Deployment image.

## Prepare a real plan

Read the [operating requirements](../../../../blocs/searchbloc/terraform/kubernetes/production/)
first. Use protected remote state and pin the checkout and provider versions.
The example expects a default StorageClass, a pre-existing namespace, a Secret
containing `MEILI_MASTER_KEY` and an existing writer identity. Keep client keys,
credentials and state outside Git.

Put your own values in an ignored `terraform.tfvars`. These placeholders
illustrate a cluster with a dedicated writer Secret.

```hcl
context   = "staging"
namespace = "catalog"
clients   = [{ namespace = "store", app = "api" }]
images = {
  search = "<reviewed Meilisearch image>@sha256:<digest>"
  export = "<reviewed Google Cloud CLI image>@sha256:<digest>"
}
key_secret         = "index-key"
project_id         = "example-project"
location           = "US-CENTRAL1"
bucket             = "replace-with-globally-unique-name"
writer             = "serviceAccount:exporter@example-project.iam.gserviceaccount.com"
credentials_secret = "writer-key"
```

For GKE with [Workload Identity Federation](https://cloud.google.com/kubernetes-engine/docs/how-to/workload-identity),
replace `credentials_secret` with `service_account = "exporter"` and set `writer` to
the matching federated principal below, substituting the cluster project
number and ID. Use a dedicated service account and verify the node pool supports it.

```hcl
writer = "principal://iam.googleapis.com/projects/PROJECT_NUMBER/locations/global/workloadIdentityPools/PROJECT_ID.svc.id.goog/subject/ns/catalog/sa/exporter"
```

Authenticate the providers independently with the intended operator identities.
Initialize your backend, then run `terraform plan -out=search.tfplan`.
Check the context, project, storage class, costs, IAM member and allowed labels.
Expect eight additions across the two modules with no updates or removals.
After approval, apply that exact saved plan and follow the profile's acceptance
checks. A successful plan alone cannot establish reachability or recoverability.
