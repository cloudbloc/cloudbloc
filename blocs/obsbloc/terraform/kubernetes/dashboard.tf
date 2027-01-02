locals {
  charts = [
    { title = "Scrape targets", expr = "sum(up)", unit = "short", legend = "Healthy" },
    { title = "Firing alerts", expr = "count(ALERTS{alertstate=\"firing\"}) or vector(0)", unit = "short", legend = "Firing" },
    { title = "Active series", expr = "prometheus_tsdb_head_series", unit = "short", legend = "Series" },
    { title = "Prometheus memory", expr = "process_resident_memory_bytes{job=\"prometheus\"}", unit = "bytes", legend = "RSS" },
    { title = local.probes ? "HTTP availability" : "Target availability", expr = local.probes ? "probe_success" : "up", unit = "percentunit", legend = "{{instance}}" },
    { title = local.probes ? "HTTP response time" : "Scrape duration", expr = local.probes ? "probe_duration_seconds" : "scrape_duration_seconds", unit = "s", legend = "{{instance}}" },
    { title = "Samples ingested", expr = "sum(rate(prometheus_tsdb_head_samples_appended_total[2m]))", unit = "ops", legend = "Samples per second" },
    { title = "Samples per scrape", expr = "scrape_samples_scraped", unit = "short", legend = "{{instance}}" }
  ]
  overview = {
    uid           = "obsbloc-overview"
    title         = "Obsbloc · Service overview"
    schemaVersion = 39
    refresh       = "15s"
    editable      = false
    time          = { from = "now-15m", to = "now" }
    panels = [for i, c in local.charts : {
      id         = i + 1
      type       = i < 4 ? "stat" : "timeseries"
      title      = c.title
      gridPos    = i < 4 ? { x = i * 6, y = 0, w = 6, h = 4 } : { x = i % 2 * 12, y = 4 + floor((i - 4) / 2) * 8, w = 12, h = 8 }
      datasource = local.datasource
      targets    = [{ refId = "A", datasource = local.datasource, expr = c.expr, legendFormat = c.legend }]
      fieldConfig = { defaults = merge({
        unit       = c.unit
        color      = { mode = i == 1 ? "thresholds" : "palette-classic" }
        thresholds = { mode = "absolute", steps = [{ value = null, color = "green" }, { value = 1, color = "red" }] }
      }, c.unit == "percentunit" ? { min = 0, max = 1 } : {}), overrides = [] }
    }]
  }
}
