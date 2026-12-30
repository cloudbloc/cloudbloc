locals {
  # Existing callers keep their inputs and sorted rule order.
  legacy_routes = {
    for host in toset(var.searchbloc_domains) : host => {
      service = var.searchbloc_service
      port    = var.searchbloc_port
    } if var.enable_searchbloc
  }
  reserved_hosts = toset(concat(var.domains, keys(local.legacy_routes)))
  service_routes = merge(local.legacy_routes, var.additional_routes)
  all_domains    = sort(distinct(concat(var.domains, keys(local.service_routes))))
}
