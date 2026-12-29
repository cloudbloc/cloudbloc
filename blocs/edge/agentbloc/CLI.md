# First adapter on single-node K3s

Use a reviewed checkout of this module, Python 3.10+ and Docker. Run these commands from the module directory. Build from the same checkout on repeat deployments.

```sh
export PATH="$PWD/cli:$PATH"
agentbloc init /tmp/my-gateway
cd /tmp/my-gateway
agentbloc add inventory
agentbloc test
```

Use a persistent private project directory for real deployments. The starter doubles a positive integer. Replace the implementation and its test in `adapters/inventory/`. The CLI packages one plugin.py per adapter using the framework image dependencies. It runs test_plugin.py and discovers tools in separate network-disabled containers. Tests must use synthetic fixtures. Load backend credentials only when actually needed so discovery works offline. Avoid duplicate tool names across adapters.

## Choosing a registration style

One operation can use the generated plain class. For several independent handlers, use a Toolkit to keep schema, description and dispatch together. Replace plugin.py with this example and update its tests.

```python
from toolkit import Toolkit

STOCK = {"board": 3, "helmet": 0}


class Adapter(Toolkit):
    def __init__(self):
        super().__init__()

        @self.tool("inventory_count", sku={"type": "string", "minLength": 1})
        def count(sku: str) -> dict:
            """Return units available for one SKU."""
            return {"units": STOCK.get(sku, 0)}

        @self.tool("inventory_low", threshold={"type": "integer", "minimum": 0})
        def low(threshold: int) -> list[str]:
            """List SKUs at or below the threshold."""
            return [sku for sku, units in STOCK.items() if units <= threshold]
```

When the adapter starts, each decorator stores the schema, docstring and callable on that instance. It returns the original function. Required arguments must match its signature. The same sidecar and schema validation serve both styles. A call to inventory_count with a numeric sku fails before count runs. Authorization, record ownership and retry rules still belong in the adapter or its backend.

## Dedicated deployment

1. Follow the [module setup](README.md#installation) for a dedicated remote-managed tunnel, Access application restricted to one service token, namespace and agentbloc-tunnel Secret. Start fresh. Never point a new Terraform state at a shared tunnel or an existing deployment.
2. Fill agentbloc.json with the edge identifiers and dedicated namespace. Leave enabled false initially. Set optional `"adapter_secrets": {"inventory": "inventory-credentials"}` for pre-created Secrets. Never store credential values here. Keep a private backup of the ignored config and .agentbloc/terraform state and lock file.
3. Run `agentbloc invite` in a private terminal. Enter the existing Access service token ID and secret. This creates a new independent bearer token and verifier for the gateway. Create the verifier once with `k3s kubectl create -f .agentbloc/invite/gateway.json`. A second invite refuses to overwrite files. Use a separate project and deployment for another principal.
4. Supply CLOUDFLARE_API_TOKEN through your operator environment. With Terraform 1.5+ run `agentbloc deploy` for a plan. Review all DNS and ingress changes. The CLI owns the full ingress list. For a rollout use `agentbloc deploy --apply` with local k3s ctr and k3s kubectl permissions. Verify the local cluster and type the hostname at the prompt. The command builds and tests again, imports images, applies Terraform and waits for Kubernetes rollout. Terraform and Kubernetes updates are separate. On failure inspect state and restore the previous configuration and images before retrying.
5. Verify Access policy and initial denial, then set enabled true and repeat the reviewed rollout. Transfer only client.json through an approved secure channel. Store AB_HOST as configuration and the three credentials as HTTP secrets restricted to the exact host. Verify discovery with client.py tools, a read and invalid-credential denial. No invitation is emailed. Revoke the service token at Access to disable access.

The CLI does not provision Access identities or existing backend accounts. Use the module directly for custom Dockerfiles, multi-node image distribution or existing Terraform roots.
