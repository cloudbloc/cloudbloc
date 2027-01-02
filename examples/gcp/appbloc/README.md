# Appbloc on an existing GKE cluster

Start with [main.tf](main.tf) for the actual module call. This example uses
the GKE module in this checkout, serves [static HTML](static/index.html) and requests a
new DNS zone. For Cloud Run use the [separate example](cloud-run/).

1. Set the [inputs](variables.tf) privately. [The provider](providers.tf)
   looks up the existing cluster by project, region and cluster name.
   Check the global IP name, Cloud Armor policy, hostnames and application
   namespace.
2. Follow the [GCS backend steps](../../README.md#use-an-example-in-your-project).
   Keep an existing deployment on its current backend and state.
3. Review the plan for DNS, IP, load balancer, certificate and workload
   changes. If another stack owns DNS, review the GKE module's DNS inputs
   and change the example's `create_dns_zone = true` before planning.
   Never delegate an existing domain as part of a test.

For an approved rollout, confirm the workload is ready, the certificate
is active and HTTPS serves the expected page. Check the HTTP redirect too.
Provider downloads and validation alone do not require a running cluster.
