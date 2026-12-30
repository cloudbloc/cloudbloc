# Agentbloc example

This root shows a synthetic files adapter. Set agentbloc_image to your published image digest and replace the
hostname before deploying. Keep the real root, credentials and state private.
The secret reference names an existing Kubernetes Secret. No token belongs
in this example.

Use a dedicated tunnel and hostname. Applying Terraform manages DNS and
tunnel ingress even with enabled set to false. That flag controls whether
the route serves requests. It does not disable resource management.
Use backend-disabled validation for an offline configuration check after
installing the provider. The deployment output is a manifest for a separate
Kubernetes rollout.
