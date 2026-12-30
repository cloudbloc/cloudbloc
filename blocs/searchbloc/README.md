# searchbloc

- [gke module](terraform/gke/) · [example](../../examples/gcp/searchbloc/)

Supply an existing namespace. The service is available inside the cluster on
port 80. Use your own ingress or share [Obsbloc routing](../obsbloc/) in the
same namespace. The GCP example defaults to the historical shared namespace.
Before updating, check any previously ignored namespace override. A different
namespace can replace workloads and storage claims.
