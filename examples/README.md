# Terraform examples

Pick a [bloc and runtime](../blocs/) and open the linked example. Each target
has a Terraform root. You can use the modules in your existing Terraform
workflow without installing Cloudbloc, creating a Cloudbloc project or using
its lock file.

## Try a mock plan

From the repository root with Terraform 1.9 or later, run

```sh
cd examples/edge/searchbloc/production
terraform init -backend=false
terraform test
```

Initialization downloads providers. The tests use synthetic inputs and mock
both Kubernetes and Google Cloud, including an in-memory apply and an image
update. They do not contact a cluster or create a bucket.

## Use an example in your project

1. Read the example's `main.tf` and `variables.tf`. Some examples use a
   pinned release. Others use a relative path into this checkout. When moving
   a module call to your own project, pin its Git source to a reviewed release
   or commit and keep your own providers, authentication and backend.
2. Supply environment values privately. Keep state and saved plans protected.
   For an existing deployment, check [migration guidance](../docs/catalog-migration.md)
   before changing paths, sources, inputs or state.
3. In the chosen example directory, initialize only the intended backend.

| Example configuration | First initialization |
| --- | --- |
| No backend declared | `terraform init` uses local state by default. Configure your team backend before a shared deployment. |
| GCS backend declared | Copy `backend/prd.conf.example` to the ignored `backend/prd.conf`, supply the state bucket and verify the configured prefix, then run `terraform init -backend-config=backend/prd.conf`. |

Run `terraform validate`, then `terraform plan`. Review resource ownership,
costs and access before applying. A successful validation only checks the
configuration. CI uses the modules in the current checkout for all 14 examples,
so verify any release pins separately.

The [optional CLI](../cli/) offers previews and rendering for selected products.
[Advanced customization](../docs/runtimes/customization.md) is for projects
that need to maintain changes to a supported Terraform resource.
