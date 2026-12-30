# Kubernetes resource migration

Terraform 1.7 or later is required. New installations need no imports.
For existing installations, keep your current revision until you have reviewed
a migration plan. Disable automatic applies during this process.

This changes the Terraform types used by Appbloc on GKE, Obsbloc, Searchbloc
and Dropbloc. Appbloc on generic Kubernetes already uses versioned resources.
The Kubernetes provider can reject cross-type moved blocks. Each migration
file uses removed blocks with destroy disabled so Terraform can forget the
old addresses without deleting the objects. **Imports are still required.**
An apply without imports can leave resources unmanaged or attempt to create
duplicates. See [provider migration notes](https://registry.terraform.io/providers/hashicorp/kubernetes/latest/docs/guides/versioned-resources).

## Prepare a private plan

1. Verify the original module pin, provider lock, workspace, backend and
   cluster context. Take a private state backup and check the original plan.
   Start with a clean plan. Keep image strings, storage, routing, credentials
   and module labels unchanged. Separate unrelated upgrades.
2. From the existing initialized root, point CLOUDBLOC at a trusted checkout
   containing this helper. The example uses a single direct child module
   named dropbloc. Use the matching product and `--module` for another label.
   The helper supports singleton and numeric count instances. Review nested
   modules, for_each instances and nonstandard resource IDs manually.
   State and plan output can contain secrets. Keep them out of logs and Git.

   ```bash
   set -euo pipefail
   umask 077
   review=$(mktemp -d)
   terraform show -json | python3 "$CLOUDBLOC/scripts/migrations/kubernetes_v1.py" dropbloc > "$review/imports.tf"
   ```

3. Inspect the generated file. Match each old address to its new address
   and verify the Kubernetes ID against the actual namespace and object.
   Keep existing v1 objects separate even if they have similar names.
   Only proceed if each legacy instance has exactly one import.
4. In a private working copy of the same root, update the module revision,
   include the reviewed imports as cloudbloc-v1-imports.tf in the root and run
   `terraform init -lockfile=readonly` followed by `terraform plan`.
   Verify the backend and workspace again first. Never initialize a new
   state to work around missing objects.

## Review criteria

Expect one forget and one import per migrated instance. Stop for any create,
destroy, replacement, missing import or unexpected update. In particular,
inspect secret data, service IPs, selectors, PVC bindings and pod templates.
An import may show provider-only settings such as wait_for_rollout and
wait_for_service_account_token. Review those separately before authorizing
any writes. No helper here applies changes or edits existing state.

After an independently approved migration, remove the temporary imports and
require a fresh no-change plan. Check service health and storage bindings.
Before apply, rollback means returning to the original checkout. After a
partial apply, freeze writes and reconcile the actual state and objects
before changing pins or restoring any backup.
