# sitebloc (example)

This example demonstrates how to host a static site using the sitebloc module.

This example uses the [GCS module](../../../blocs/sitebloc/terraform/gcs/) in this checkout.

Commands
```bash
cd examples/gcp/sitebloc
terraform init -upgrade
terraform plan -var-file=example.tfvars
```
