# obsbloc

- [Standalone Kubernetes module](terraform/kubernetes/) · [example](../../examples/edge/obsbloc/)
- [gke module](terraform/gke/) · [example](../../examples/gcp/obsbloc/)

## Share an existing GKE ingress

Within the module call, map each extra host to a service in the ingress
namespace. The same hosts drive ingress rules, certificate names and DNS.

```hcl
additional_routes = {
  "search.example.org" = { service = "searchbloc", port = 80 }
}
```

Existing enable_searchbloc and searchbloc_* inputs continue to work. When
migrating, remove the old mapping in the same change. Duplicate hosts fail
during planning. Review public exposure and service authentication first.
