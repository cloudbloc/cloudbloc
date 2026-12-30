# Sitebloc dynamic sites

Use this submodule for a private Cloud Run application with a submission and
publication workflow. The parent module remains the static website entry point.
Use separate Terraform roots for static and dynamic sites because the modules
require different Google provider versions.

Start with the [example](../../../../examples/gcp/sitebloc/dynamic).
Supply a project with billing enabled and a unique service account compatible
name. On the first apply leave image empty to create the repository, bucket
and runtime identity. Push a container to the repository output and set image
to its full URL pinned by SHA256 digest. Apply again to create the service.
Keep the digest configured. Clearing it requests service deletion.

The container listens on port 8080 and receives DOCUMENT_BUCKET. It can
create pending/ objects and read published/ objects. Use a separate reviewer
identity to publish. Pending objects expire after 90 days. Public bucket
access is blocked. Invocation requires IAM. The service scales to zero with
a maximum of two instances per revision. Storage and requests can incur costs.

For another site use a separate state and name. Set manage_project_services
to false if the project APIs are already managed elsewhere. API enablement
is retained on destroy. The data bucket and service have deletion guards.
