# Runtime boundaries

A target describes how a product runs. Location alone does not determine the target.

| Target | Environment-specific responsibilities |
|---|---|
| kubernetes | Cluster credentials, node storage, service reachability and optional tunnels |
| gke | Google IAM, GKE APIs, load balancing, certificates and DNS as required by the bloc |
| compose | Docker daemon, local volumes, device access and host networking |
| gcs | Bucket policies and static content delivery |
| cloud-run | Regional service, service identity, scaling and backing storage |

Keep product-specific Terraform in the [catalog](../blocs/). Reuse existing provider
helpers under [modules](../modules/) when products share a dependency. Add a target
only with a working implementation, an example and tests. A hosted VM can run
Compose, but a device integration still needs connectivity to the device.
