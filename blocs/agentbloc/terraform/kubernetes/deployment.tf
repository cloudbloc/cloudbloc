locals {
  security = {
    allowPrivilegeEscalation = false
    readOnlyRootFilesystem   = true
    capabilities             = { drop = ["ALL"] }
  }

  gateway = {
    name            = "gateway"
    image           = var.image
    imagePullPolicy = "IfNotPresent"
    securityContext = local.security
    env = [
      { name = "ADAPTERS", value = jsonencode(keys(var.adapters)) },
      { name = "CLIENT_SHA256", valueFrom = { secretKeyRef = { name = "agentbloc-gateway", key = "CLIENT_SHA256" } } }
    ]
    resources      = { requests = { cpu = "10m", memory = "48Mi" }, limits = { cpu = "500m", memory = "384Mi" } }
    volumeMounts   = concat([{ name = "tmp", mountPath = "/tmp" }], [for id in keys(var.adapters) : { name = "ipc-${id}", mountPath = "/adapters/${id}", readOnly = true }])
    readinessProbe = { exec = { command = ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/ready', timeout=3)"] }, periodSeconds = 15, timeoutSeconds = 4 }
  }

  connector = {
    name            = "connector"
    image           = var.connector_image
    securityContext = local.security
    args            = ["tunnel", "--no-autoupdate", "run"]
    env             = [{ name = "TUNNEL_TOKEN", valueFrom = { secretKeyRef = { name = "agentbloc-tunnel", key = "token" } } }]
    resources       = { requests = { cpu = "10m", memory = "32Mi" }, limits = { cpu = "300m", memory = "160Mi" } }
  }

  adapters = [for id, cfg in var.adapters : {
    name            = "adapter-${id}"
    image           = cfg.image
    imagePullPolicy = "IfNotPresent"
    securityContext = local.security
    command         = ["gunicorn", "--bind", "unix:/ipc/adapter.sock", "--threads", "3", "--timeout", "45", "--worker-tmp-dir", "/tmp", "sidecar:create_app()"]
    envFrom         = cfg.secret_ref == null ? [] : [{ secretRef = { name = cfg.secret_ref } }]
    env             = [for key, val in cfg.env : { name = key, value = val }]
    resources       = { requests = { cpu = "10m", memory = "40Mi" }, limits = { cpu = "500m", memory = "384Mi" } }
    volumeMounts    = [{ name = "ipc-${id}", mountPath = "/ipc" }, { name = "tmp-${id}", mountPath = "/tmp" }]
  }]

  deployment = {
    apiVersion = "apps/v1"
    kind       = "Deployment"
    metadata   = { name = "agentbloc", namespace = var.namespace }
    spec = {
      replicas = 1
      selector = { matchLabels = { app = "agentbloc" } }
      template = {
        metadata = { labels = { app = "agentbloc" } }
        spec = {
          automountServiceAccountToken = false
          enableServiceLinks           = false
          securityContext              = { runAsNonRoot = true, runAsUser = 65532, runAsGroup = 65532, fsGroup = 65532, seccompProfile = { type = "RuntimeDefault" } }
          containers                   = concat([local.gateway, local.connector], local.adapters)
          volumes = concat([{ name = "tmp", emptyDir = { sizeLimit = "16Mi" } }],
            [for id in keys(var.adapters) : { name = "ipc-${id}", emptyDir = { sizeLimit = "1Mi" } }],
          [for id in keys(var.adapters) : { name = "tmp-${id}", emptyDir = { sizeLimit = "16Mi" } }])
        }
      }
    }
  }
}
