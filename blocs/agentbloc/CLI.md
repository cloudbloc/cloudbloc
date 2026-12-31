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

## Guided deployment

For new projects use the [Cloudbloc commands](../../cli/README.md#set-up-a-private-agentbloc-gateway).
This section describes the managed workflow. The standalone commands below
remain available for adapter development and existing installations.

Use a trusted Linux host, local Docker, Terraform 1.7+, a single local K3s
node with permission to use kubectl and ctr, and an unused dedicated hostname.
The operator must be able to create and read namespaces and Secrets. Verify
the selected cluster and check for overlapping Access policies before starting.
Settings, local Terraform state, and private invitation files live under
`cloudbloc-agentbloc/`. Back up that directory securely. Keep agentbloc.json
and .agentbloc out of version control and external build contexts.

1. Supply the operator token described below. For discovery, also allow zone
   listing and Zero Trust organization reads. The CLI looks up the closest
   matching active zone visible to the token and reads the team's auth domain.
   Alternatively, set all three fields (account, zone and team) manually.
2. Run `cloudbloc deploy agentbloc`. Review the selected hostname and team.
   The CLI checks namespace availability, then runs the two bootstrap
   confirmations below. The token can remain active if you cancel later.
3. Review the namespace prompt. Cloudbloc creates the namespace and two
   Secrets using stdin. It verifies ownership on retry and refuses to adopt
   unmanaged resources or overwrite changed credentials. Provide any extra
   adapter Secrets separately. Review the DNS and ingress plan before confirming.
4. The first rollout must complete with enabled false. Verify the disabled
   endpoint denies requests and the Access policy selects only the intended
   service token. Set enabled to true in `cloudbloc-agentbloc/agentbloc.json`
   and deploy again. Verify discovery, a synthetic read and invalid-credential
   denial. A successful rollout alone cannot establish external access.

If a step fails, inspect the private records and the live target before
retrying. No automatic infrastructure deletion occurs. Do not run manual
Secret installation alongside this workflow or point it at an existing
gateway. Use the existing manual commands for older installations.

### Rotate the Cloudflare Access client secret

```sh
cloudbloc rotate agentbloc
cloudbloc rotate agentbloc --apply --grace-minutes 15
```

The first command previews locally. The second checks the remote service
identity, requests hostname confirmation and [rotates the client secret](https://developers.cloudflare.com/api/zero-trust/access/service-tokens/methods/rotate/).
Use 0 for immediate expiry of the previous secret or 1–60 minutes for a
handoff. Update the authorized client's HTTP secret securely using the new
private client.json and verify access before the old secret expires.
This does not rotate the independent gateway bearer credential or tunnel
token, renew the service token lifetime, or update client devices.
If rotation is interrupted, check the service identity and client file before
reconciling .agentbloc/bootstrap/rotation.pending. Treat a lost response as
an uncertain rotation and recover in Cloudflare before clearing the marker.

## Bootstrap Cloudflare

Use this path for a **fresh** dedicated hostname and one machine identity.
Existing deployments keep the [manual path](#dedicated-deployment).
Start from a trusted checkout and a private project created by `agentbloc init`.
Use Terraform 1.7+ and a Cloudflare account with an active DNS zone and
Zero Trust team. In agentbloc.json set the following values.

| Field | Value |
| --- | --- |
| namespace | A new, dedicated K3s namespace |
| edge.account | Cloudflare account ID |
| edge.zone | Zone ID in that account |
| edge.team | Team slug, without the cloudflareaccess.com suffix |
| edge.hostname | A new hostname such as agent.example.com |

Keep enabled false and leave tunnel and audience empty. Check for overlapping
wildcard and path policies manually. The CLI checks the exact DNS name and
looks for an existing Access app on that domain. It cannot discover every
overlapping policy. Keep the Cloudflare operator token in the environment
as `CLOUDFLARE_API_TOKEN`. Scope it to the target account and zone for zone
read, DNS read/write, tunnel administration, Access apps and policies, and
Access service tokens. Never give this operator token to the agent.

```sh
agentbloc bootstrap
agentbloc bootstrap --apply
```

The first command previews intent offline. The second asks for the hostname
before issuing a [one-year Access service token](https://developers.cloudflare.com/api/zero-trust/access/service-tokens/methods/create/).
Only its UUID enters the [bootstrap Terraform module](bootstrap/cloudflare/).
Review the plan and confirm the hostname again to create a remotely managed
tunnel and one Access application with a single Service Auth policy scoped to
that token. Bootstrap rejects updates and deletes. It records the tunnel ID
and audience in agentbloc.json and retrieves the [tunnel token](https://developers.cloudflare.com/tunnel/reference/tunnel-tokens/)
directly. No credential values are written to Terraform inputs.

Check the K3s target. Create the configured namespace and install the two
generated Secrets once. Replace agentbloc-demo if you changed the namespace.

```sh
k3s kubectl create namespace agentbloc-demo
k3s kubectl create -f .agentbloc/invite/gateway.json
k3s kubectl create -f .agentbloc/invite/tunnel.json
agentbloc deploy
agentbloc deploy --apply
```

Do not run invite again. Deploy owns DNS and the complete tunnel ingress
list. Review both before applying. Verify the disabled route first, then
follow step 5 below. Only share .agentbloc/invite/client.json with the
intended user through a secure channel. Backend accounts and adapter Secrets
remain operator-managed.

### Recovery

Keep encrypted backups of agentbloc.json and .agentbloc, including both
Terraform states, provider locks and private invitation files. Run only one
operator per project. Cancellation after the first confirmation can leave
an active token. Resume with the same directory and settings. If issuance
was interrupted and credentials are incomplete, check Cloudflare and revoke
any orphan before starting fresh. Do not delete state or reuse another
project's tunnel. After partial apply, reconcile the bootstrap state with
Cloudflare before retrying. For retirement, revoke the token, remove the
gateway and DNS route first, then review removal of the dedicated Access
app and tunnel using the bootstrap state. Token renewal and revocation are
manual. Bootstrap is for initial setup only.

## Dedicated deployment

1. Follow the [module setup](README.md#installation) for a dedicated remote-managed tunnel, Access application restricted to one service token, namespace and agentbloc-tunnel Secret. Start fresh. Never point a new Terraform state at a shared tunnel or an existing deployment.
2. Fill agentbloc.json with the edge identifiers and dedicated namespace. Leave enabled false initially. Set optional `"adapter_secrets": {"inventory": "inventory-credentials"}` for pre-created Secrets. Never store credential values here. Keep a private backup of the ignored config and .agentbloc/terraform state and lock file.
3. Run `agentbloc invite` in a private terminal. Enter the existing Access service token ID and secret. This creates a new independent bearer token and verifier for the gateway. Create the verifier once with `k3s kubectl create -f .agentbloc/invite/gateway.json`. A second invite refuses to overwrite files. Use a separate project and deployment for another principal.
4. Supply CLOUDFLARE_API_TOKEN through your operator environment. With Terraform 1.5+ run `agentbloc deploy` for a plan. Review all DNS and ingress changes. The CLI owns the full ingress list. For a rollout use `agentbloc deploy --apply` with local k3s ctr and k3s kubectl permissions. Verify the local cluster and type the hostname at the prompt. The command builds and tests again, imports images, applies Terraform and waits for Kubernetes rollout. Terraform and Kubernetes updates are separate. On failure inspect state and restore the previous configuration and images before retrying.
5. Verify Access policy and initial denial, then set enabled true and repeat the reviewed rollout. Transfer only client.json through an approved secure channel. Store AB_HOST as configuration and the three credentials as HTTP secrets restricted to the exact host. Verify discovery with client.py tools, a read and invalid-credential denial. No invitation is emailed. Revoke the service token at Access to disable access.

The manual path uses an existing Access identity. Use the module directly for custom Dockerfiles, multi-node image distribution or existing Terraform roots.

## Typed methods and local approval

Run `agentbloc add orders --typed` to generate two methods and a test. Use a class named Adapter or define exactly one local class with decorated methods and a zero-argument constructor. An explicit Adapter export takes precedence. Here is a standalone plugin.py using synthetic data.

```python
from agentbloc import tool


class Orders:
    @tool
    def get_order(self, order_id: int) -> dict:
        """Look up an order."""
        return {"id": order_id, "status": "example"}

    @tool(approval_required=True)
    def cancel_order(self, order_id: int) -> dict:
        """Simulate cancelling an order."""
        return {"simulated_cancellation": order_id}
```

The method name is the public tool name. Its docstring describes the operation. Annotate all required parameters with str, int, float, bool, typed lists, string-keyed dictionaries or unions of these types. Nullable inputs still require a key. Defaults, variadic parameters and async handlers are unsupported. Return JSON-compatible values. Use explicit schemas for custom constraints. Avoid mixing registration styles within one class.

A protected call returns `pending_approval` and a request ID. No write has happened yet. An operator with trusted pod exec access can inspect the exact request and type the prompted confirmation. Replace the namespace, adapter container and ID with your own.

```sh
kubectl -n agentbloc-demo exec -it deployment/agentbloc -c adapter-orders -- python -m agentbloc approve REQUEST_ID
kubectl -n agentbloc-demo exec -it deployment/agentbloc -c adapter-orders -- python -m agentbloc reject REQUEST_ID
```

Use one command per request. The remote client cannot approve via MCP. The operator process creates a fresh adapter instance, revalidates arguments and consumes the request before running the method. Check current record versions and permissions in the backend. Use idempotency keys for real writes. A repeated submission creates a new request. Verify backend state after each attempt.

The private SQLite queue stores plaintext arguments in the adapter's temporary volume. Keep credentials and sensitive payloads out of requests. Limit is 64 pending requests per adapter and 32 KiB of encoded arguments per request. Requests expire after 15 minutes and are pruned on subsequent queue activity. Pod replacement drops the queue. This supports one pod with a dedicated operator and provides no durable audit log. Review trusted adapter code before deployment. Direct Python calls bypass the sidecar.
