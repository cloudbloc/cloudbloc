# Agentbloc on Kubernetes

See the [developer CLI and decorator example](CLI.md) for a new single-node project.

This module exposes one principal's configured adapters through a stateless MCP endpoint at /mcp. Deploy a separate namespace, hostname, Access audience, dedicated tunnel and service token per user. No inbound Service is needed. Cloudflared must verify the audience before connecting to pod loopback. Never share a tunnel with unrelated apps because this module manages its complete ingress list.

## Installation

For a new single-node project, [bootstrap Cloudflare with the CLI](CLI.md#bootstrap-cloudflare)
to provision the service token, dedicated tunnel and Access application.
For existing resources or manual installation, follow the steps below.

1. Build the included Dockerfile and publish to an authorized registry or import into your cluster. Run python -m unittest discover with the image dependencies. Use a digest or immutable tag.
2. Create a dedicated remotely managed Cloudflare tunnel and an Access application on your hostname with only one Service Auth rule restricted to the intended service token. Avoid bypass policies. Terraform manages DNS and ingress. Access and credential lifecycle are operator-managed.
3. Create the namespace and three Kubernetes Secrets outside Terraform. agentbloc-tunnel takes token. agentbloc-files takes DAV_USER, DAV_SECRET (revocable Nextcloud app password), DAV_HOST (trusted Host header). agentbloc-gateway takes CLIENT_SHA256 (lowercase SHA256 of an independent random client token without newline). Use a dedicated non-admin account where possible. This adapter relies on an isolated trusted HTTP network between the pod and Nextcloud. Do not point it across a public network.
4. Start with enabled and allow_write false. Apply Terraform, then render the deployment with terraform output -json deployment and pipe it into kubectl apply -f -. Reapply the manifest after changing settings. Restart the deployment after rotating secrets. Validate denials and a read with a test account before enabling writes.
5. Set AB_HOST to the hostname and supply AB_CLIENT_ID, AB_CLIENT_SECRET and AB_TOKEN as domain-limited HTTP secrets in a dedicated client environment. Use python3 client.py tools to discover the available operations. The client supports the JSON response subset of MCP Streamable HTTP (2025-06-18) with custom machine authentication. Native clients must support all required headers.

## Limits and security

The tool set covers files, not calendars, contacts, sharing administration or server settings. List one directory at a time. Use relative paths, an empty string for home, and base64 data for transfers up to 8 MiB. Percent signs, backslashes and control characters in paths are unsupported. Replacement, move, copy and single-file deletion require current quoted ETags. Destinations must be new. Deletion also requires the exact path as confirm. This argument is a guard against accidental calls, not an independent human approval. Never grant write access to untrusted agents. Treat remote content as data. The app password itself may authorize more than the tools and must remain secret.

Logs record tool names and success only. Rate limit is 90 authenticated RPC requests per minute per process. Optional typed tools can use a temporary SQLite approval queue. No durable approval history, OAuth enrollment or guaranteed undo. Revoke Access and the app password to disable the client. Keep user data backups independent.

## Add a custom adapter

Each entry in the Terraform adapters map starts one reviewed container. The gateway discovers tools over separate Unix sockets and rejects duplicate names. No code is loaded from client requests. All tools share the same caller identity. Containers share a pod network, so use separate deployments for different trust boundaries. Never put credentials in env or Terraform state. Use secret_ref for a Kubernetes Secret dedicated to that adapter.

In your own project create plugin.py with an Adapter class. Each tool declares a description and required fields. Fields default to strings. Use `field_schema(tool, field)` for per-tool constraints. Existing `schema(field)` plugins still work. The sidecar checks JSON Schema Draft 2020-12 declarations at startup and validates arguments before calling the adapter. Use self-contained schemas. Remote references are disabled. Keep domain rules and permissions in `run`. The instance serves concurrent requests.

When upgrading, replace intentionally public `ValueError` messages with `from contract import ToolError` and raise `ToolError` with safe text. Ordinary exceptions now return generic messages.

```python
class Adapter:
    tools = {"demo_double": ("Double a positive integer", ["number"])}

    def field_schema(self, tool, field):
        return {"type": "integer", "minimum": 1}

    def run(self, name, args):
        return {"answer": args["number"] * 2}
```

Build your image using the same framework version as the gateway.

```dockerfile
FROM registry.example.org/agentbloc:0.3
COPY --chmod=0444 plugin.py /srv/plugin.py
```

Add this entry inside adapters in the example root, publish or import the image and reapply. Run python3 client.py tools and then echo '{"number":21}' | python3 client.py demo_double. Remove the entry and roll out again to disable it.

```hcl
demo = { image = "registry.example.org/demo:1" }
```

For upgrades from the combined gateway move CLIENT_SHA256 into agentbloc-gateway, move DAV_SERVER and ALLOW_WRITE to the files adapter env and supply separate images for other integrations. Preserve the old deployment and Secrets for rollback until discovery and authenticated reads pass. The generic client passes arguments unchanged, including any adapter-specific retry IDs.

## Python package boundaries

Install the adapter SDK from this directory with `python -m pip install .` in a virtual environment. The wheel includes typed tools and contract validation. The image adds HTTP routing, storage and the built-in adapter. The CLI and Terraform entry points stay at their existing paths.

```python
from agentbloc import bind, tool
from agentbloc.core.contracts import compile_tools


class Inventory:
    @tool
    def lookup(self, sku: str) -> dict:
        """Return a product identifier."""
        return {"sku": sku}


catalog = compile_tools(bind(Inventory()))
assert catalog["lookup"].validator.is_valid({"sku": "example"})
```

- `agentbloc/sdk` binds decorated methods to the adapter protocol. Existing adapters can implement tools and run directly.
- `agentbloc/core` defines the adapter and approval store protocols, public errors and validated tool contracts.
- `agentbloc/runtime` hosts the gateway, socket registry, request handling and operator review. Calls through the sidecar enforce approval policy. Direct function calls bypass it.
- `agentbloc/storage` implements atomic claims for short-lived review requests. A replacement store must reject expired or previously claimed requests before any handler runs.
- `agentbloc/adapters` contains the Nextcloud integration. Private plugins continue to replace plugin.py in the derived image.

Run `python -m unittest discover -s tests` with image dependencies and `python -m unittest discover -s cli` for the CLI. The root Python modules preserve existing import paths and Gunicorn commands.

## Deployment

- [kubernetes module](terraform/kubernetes/) · [example](../../examples/edge/agentbloc/)
