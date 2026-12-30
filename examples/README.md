# Examples

Start with [local-to-cloud testing](appbloc/) or choose a [product and target](../blocs/).
The edge and GCP directories retain existing deployment roots and backend paths.
Pinned Git sources load released code. To test this checkout, use the local
source shown in the corresponding example. Inspect the backend and credentials
before initializing any deployment root.

## Prepare a deployment root

Use a private checkout for real deployment inputs. In roots with a GCS
backend, copy backend/prd.conf.example to backend/prd.conf and supply your
state bucket. Set required inputs in a private terraform.tfvars file.
Review the [input migration guide](../docs/catalog-migration.md) first for
existing deployments. Run Terraform from the selected root.

```sh
terraform init -backend-config=backend/prd.conf
terraform plan
```

The CLI demo uses no backend. Cloud Run CLI state stays in the project folder.
