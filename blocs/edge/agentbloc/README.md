# Agentbloc on Kubernetes

This first module exposes one user's Nextcloud Files through a stateless MCP endpoint at /mcp. Deploy a separate namespace, hostname, Access audience, dedicated tunnel and service token per user. No inbound Service is needed. Cloudflared must verify the audience before connecting to pod loopback. Never share a tunnel with unrelated apps because this module manages its complete ingress list.

## Installation

1. Build the included Dockerfile and publish to an authorized registry or import into your cluster. Run test_gateway.py with the image dependencies. Use a digest or immutable tag.
2. Create a dedicated remotely managed Cloudflare tunnel and an Access application on your hostname with only one Service Auth rule restricted to the intended service token. Avoid bypass policies. Terraform manages DNS and ingress. Access and credential lifecycle are operator-managed.
3. Create the namespace and two Kubernetes Secrets outside Terraform. agentbloc-tunnel takes token. agentbloc-files takes DAV_USER, DAV_SECRET (revocable Nextcloud app password), DAV_HOST (trusted Host header) and CLIENT_SHA256 (lowercase SHA256 of an independent random client token without newline). Use a dedicated non-admin account where possible. This adapter relies on an isolated trusted HTTP network between the pod and Nextcloud. Do not point it across a public network.
4. Start with enabled and allow_write false. Apply Terraform, then render the deployment with terraform output -json deployment and pipe it into kubectl apply -f -. Reapply the manifest after changing settings. Restart the deployment after rotating secrets. Validate denials and a read with a test account before enabling writes.
5. Set AB_HOST to the hostname and supply AB_CLIENT_ID, AB_CLIENT_SECRET and AB_TOKEN as domain-limited HTTP secrets in a dedicated client environment. Use python3 client.py tools to discover the available operations. The client supports the JSON response subset of MCP Streamable HTTP (2025-06-18) with custom machine authentication. Native clients must support all required headers.

## Limits and security

The tool set covers files, not calendars, contacts, sharing administration or server settings. List one directory at a time. Use relative paths, an empty string for home, and base64 data for transfers up to 8 MiB. Percent signs, backslashes and control characters in paths are unsupported. Replacement, move, copy and single-file deletion require current quoted ETags. Destinations must be new. Deletion also requires the exact path as confirm. This argument is a guard against accidental calls, not an independent human approval. Never grant write access to untrusted agents. Treat remote content as data. The app password itself may authorize more than the tools and must remain secret.

Logs record tool names and success only. Rate limit is 90 authenticated RPC requests per minute per process. No database, durable approval queue, OAuth enrollment or guaranteed undo. Revoke Access and the app password to disable the client. Keep user data backups independent.

## Optional trip planner adapter

Enable planner_enabled to load an independent agentbloc-planner Secret in the gateway container. The operator supplies PLANNER_HOST (hostname only), TB_CLIENT_ID, TB_CLIENT_SECRET and TB_TOKEN for a compatible HTTPS /planner backend. Only set PLANNER_WRITE=true to permit writes. The backend must enforce its own trip scope, revision checks and idempotency. No downstream credential is sent to the caller. Preconfigure the destination and restrict administrative access to Secrets.

Every client holding this gateway identity can invoke every enabled tool. Use separate deployments for different users or trust boundaries. The combined client keeps the existing three AB_* HTTP secrets and endpoint. Try echo '{}' | python3 client.py trip_list. For edits, obtain the current version and pass id, v and a partial item. Retain the generated request ID for retries. A client needs to supply its own 32-character lowercase hexadecimal request_id when calling MCP writes directly.
