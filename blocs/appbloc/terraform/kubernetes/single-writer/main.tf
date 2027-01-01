resource "kubernetes_manifest" "app" {
  manifest = {
    apiVersion = "apps/v1"
    kind       = "Deployment"
    metadata   = { name = var.app.name, namespace = var.app.namespace }
    spec = {
      replicas = 1
      strategy = { type = "Recreate" }
      selector = { matchLabels = { app = var.app.name } }
      template = {
        metadata = { labels = { app = var.app.name } }
        spec = {
          hostNetwork                  = var.app.host_network
          automountServiceAccountToken = false
          securityContext = {
            runAsNonRoot   = true
            runAsUser      = var.app.uid
            runAsGroup     = var.app.uid
            fsGroup        = var.app.uid
            seccompProfile = { type = "RuntimeDefault" }
          }
          containers = [{
            name            = var.app.name
            image           = var.app.image
            imagePullPolicy = var.app.pull_policy
            env = [for e in var.app.environment : merge(
              { name = e.name },
              e.secret == null ? { value = e.value } : {},
              e.secret == null ? {} : { valueFrom = { secretKeyRef = e.secret } }
            )]
            resources = { requests = var.app.requests, limits = var.app.limits }
            securityContext = {
              allowPrivilegeEscalation = false
              readOnlyRootFilesystem   = true
              capabilities             = { drop = ["ALL"] }
            }
            readinessProbe = {
              tcpSocket     = merge({ port = var.app.port }, var.app.probe_host == null ? {} : { host = var.app.probe_host })
              periodSeconds = 5
            }
            volumeMounts = [
              { name = "data", mountPath = var.app.mount_path },
              { name = "temp", mountPath = "/tmp" }
            ]
          }]
          volumes = [
            { name = "data", persistentVolumeClaim = { claimName = var.app.claim } },
            { name = "temp", emptyDir = { sizeLimit = var.app.scratch_limit } }
          ]
        }
      }
    }
  }

  lifecycle {
    prevent_destroy = true
  }
}
