# Backup bucket

Use this module once per protected workload. It creates a new Standard bucket
with uniform access, enforced public access prevention and a single additive
[object creator grant](https://docs.cloud.google.com/iam/docs/roles-permissions/storage)
for an existing workload identity. Review inherited grants separately.

```hcl
module "archive" {
  source     = "./modules/gcp/backup-bucket"
  name       = var.bucket_name
  project_id = var.project_id
  location   = var.location
  writer     = var.export_principal
}
```

Use `module.archive.name` for the writer's destination. Choose unique object
names and use a [generation-match precondition](https://docs.cloud.google.com/storage/docs/request-preconditions)
of zero. Use a separate reader for restore. The module creates no credentials.

Objects become eligible for deletion after `expire_days` (14 by default).
The bucket adds seven days of [soft delete](https://docs.cloud.google.com/storage/docs/soft-delete).
Multiply `storage_window_days` by expected daily uploads to estimate storage.
Deletion is asynchronous. Soft-deleted bytes, operations, restores and transfers
can cost money. This is neither an immutable retention policy nor a spend cap.

Terraform prevents planned bucket destruction while the lifecycle rule is
in configuration. Removing the module also removes that guard. The provider
has `force_destroy = false`. Protect state and keep independent recovery access.
See the [Searchbloc example](../../../examples/edge/searchbloc/production/) for both identity modes.
