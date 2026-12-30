# Private HTTP service on Cloud Run

Use the [Terraform root](../../../../examples/gcp/appbloc/cloud-run/) or the
[CLI walkthrough](../../../../cli/). The module deploys a digest-pinned stateless
image with an HTTP startup probe, internal ingress, deletion protection and
a dedicated runtime identity. Supply caller IAM and network access separately.
