# Private HTTP service on Cloud Run

Use the [Terraform root](../../../../examples/gcp/appbloc/cloud-run/) or the
[CLI walkthrough](../../../../cli/). The module deploys a digest-pinned stateless
image with an HTTP startup probe, internal ingress, deletion protection and
a dedicated runtime identity by default. Supply caller IAM and network access separately.

## Add a service to an existing Terraform root

Keep the existing Google provider, backend, CI and approval workflow.
This example uses the module from a pinned checkout and a digest supplied
by the existing build pipeline.

```hcl
module "orders" {
  source = "git::https://github.com/cloudbloc/cloudbloc.git//blocs/appbloc/terraform/cloud-run?ref=9e47e962bb576ad987cec29cfedd8f70f1487bfa"

  project_id              = var.project_id
  region                  = var.region
  app_name                = "orders"
  image                   = var.orders_image
  container_port          = 8080
  manage_project_services = false
}
```

Use a compatible Google provider (7.x) and enable Run and IAM APIs
beforehand. Review the plan for a new internal service and its dedicated
runtime service account. The module leaves networking, caller IAM, registry,
state storage and CI under your control. It requires no Cloudbloc CLI or
foundation. Check for existing service and account names before adoption.
This example does not import an existing service.

## Use an identity managed by your team

The older pin above demonstrates the original defaults. For a new service
using this checkout, point the module source at the local module as shown
in the example root, or pin a revision containing `runtime_service_account`.
Add the following input to the module call:

```hcl
runtime_service_account = {
  email = module.identity.orders_email
}
```

Supply a user-managed account in the service's GCP project. The enclosing
object lets Terraform determine ownership even when the email is known
only at apply time. Appbloc attaches the identity without creating the
account or granting roles. The operator supplies deployment permissions
and runtime access. Review the account's permissions before deploying.

When upgrading an existing stack, leave the input unset. Terraform moves
`google_service_account.runtime` to `google_service_account.runtime[0]`.
Review the plan for a move without replacement. The managed account has
`prevent_destroy` while its resource block remains configured. Changing
ownership or retiring that account requires a separate migration review.
Do not remove the module to bypass this protection.
