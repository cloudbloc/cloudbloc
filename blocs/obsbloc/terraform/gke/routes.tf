variable "additional_routes" {
  description = "Extra ingress hosts mapped to services in this namespace."
  type = map(object({
    service = string
    port    = optional(number, 80)
  }))
  default  = {}
  nullable = false

  validation {
    condition = alltrue([
      for host, route in var.additional_routes :
      can(regex("^[a-z0-9][a-z0-9.-]*[a-z0-9]$", host)) &&
      trimspace(route.service) != "" &&
      route.port >= 1 && route.port <= 65535 && floor(route.port) == route.port
    ])
    error_message = "Specify a lowercase hostname, a service name and an integer port from 1 to 65535."
  }
}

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
