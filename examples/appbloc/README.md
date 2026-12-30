# Test locally, promote the same image

Run `bash tests/catalog.sh` from the repository root with Terraform 1.17.
The tests pass [one workload](workload.json) to two mocked deployment plans.
The example digest is synthetic. Provider downloads require internet access.

1. Build once. Substitute a real digest reachable from both clusters. Copy
   workload.json to a private workload.tfvars.json. Keep secrets out of it.
2. Point a disposable local root at [Kubernetes](../../blocs/appbloc/terraform/kubernetes/).
   Use local cluster credentials and pass the workload file with -var-file.
   Exercise health checks, requests and failures locally. Keep tunnels disabled.
3. For the same Kubernetes service model, use that same module on a compatible
   hosted cluster. For managed ingress, use [GKE](../../blocs/appbloc/terraform/gke/)
   with the same workload file plus separate domains, IP name and zone settings.
   Use a separate backend and review the plan and cost before provisioning.
4. Validate identity, DNS, TLS, storage and load balancer behavior in staging.
   Mock plans check container settings only. They do not run the image or test networking.
