# Cloudbloc

Cloudbloc is a collection of open-source Terraform modules and CLI tools
for running services on your own hardware or in your cloud account.
Each module, or **bloc**, covers a specific task, such as hosting an app,
running a search engine or syncing files.

Start with [Appbloc](cli/) to try an app locally before paying for cloud
infrastructure. Or pair [Agentbloc](blocs/agentbloc/) with
[Dropbloc](blocs/dropbloc/) to let an assistant work with Nextcloud files
without giving it a shell on your server.

[Why Cloudbloc](#why-cloudbloc) · [How it works](#how-it-works) · [Catalog](#choose-a-bloc) · [Project status](#project-status)

## Try Appbloc locally

Use Linux, Git, Python 3.10+ and a local Docker daemon with Compose supporting
`up --wait`. The first run downloads a digest-pinned Nginx image.

```sh
git clone https://github.com/cloudbloc/cloudbloc.git
cd cloudbloc
./cli/cloudbloc demo
```

Open [localhost](http://127.0.0.1:8080) on the Docker host. The CLI checks HTTP
readiness. Use `--port 8081` if the port is busy. Stop the demo from the same
directory with `./cli/cloudbloc demo --stop`, including after a failed start.

- Preview without Docker or writes to project state using `./cli/cloudbloc demo --dry-run`.
- Check Docker with `./cli/cloudbloc doctor`. Install a user-local link with `./cli/install`.
- [Use your own image and review a Cloud Run plan](cli/). Each target owns its own state.

## Why Cloudbloc

Cloudbloc grew out of running services on a small home server and on GCP.
Keeping the setup in code made it easier to see what changed and rebuild
a service later.

### SaaS-as-Code

[Searchbloc](blocs/searchbloc/) packages Meilisearch, persistent storage
and scheduled backups in one Terraform module. You can review a change
to backup retention alongside the rest of your search configuration.

You still manage access, upgrades and costs, and test that you can restore
the index from a backup.

## How it works

Choose a **bloc** for what you need and a **target** for where it runs.
A server at home and a rented VM can both use Docker Compose. A service
that needs a local disk or a physical device has different requirements
from a stateless HTTP app.

1. **Define the workload.** Keep the app image, port and health path together.
   Keep environment settings and credentials separate.
2. **Choose a supported target.** The [catalog](blocs/) links each product to
   its implementations and examples. Shared [foundations](foundations/) provide
   infrastructure such as a GKE cluster when a target needs one.
3. **Review what will run.** Inspect the Compose configuration or Terraform
   plan. Each deployment has its own state, permissions and network settings.

### Appbloc with Docker Compose and Cloud Run

`cloudbloc.json` defines the image digest, port and health check path once.
Appbloc uses those settings for both targets.

| Target | What Appbloc generates |
| --- | --- |
| Local | A Compose service on `127.0.0.1` |
| GCP | Terraform for a private Cloud Run service and its runtime account |

Try the workflow from the cloned repository. These commands create a local
project and print both previews without starting a container or contacting GCP.

```sh
export PATH="$PWD/cli:$PATH"
mkdir my-app && cd my-app
cloudbloc init --local
cloudbloc add appbloc --demo
cloudbloc plan
cloudbloc plan --offline --project example-project
```

The offline preview shows the proposed setup. A [connected plan](cli/)
checks actual infrastructure. Moving a database or copying local files
is a separate operation.

### Agentbloc with Nextcloud

When you ask an assistant to summarize project notes, its client calls
a file tool through the Model Context Protocol (MCP).

```text
AI client
  │  Cloudflare Access + Tunnel
  ▼
Agentbloc gateway
  ├─ Files adapter  → Nextcloud
  └─ Custom adapter → Your app
```

The client authenticates to Cloudflare Access and the gateway. The files
adapter reads the notes using its own Nextcloud app password. A custom
adapter can expose an action like adding a task without giving the client
database credentials.

For file access, deploy [Nextcloud](blocs/dropbloc/)
and follow the [Agentbloc Kubernetes guide](blocs/agentbloc/). Start with a
dedicated account, a dedicated Cloudflare Access application and read-only tools.

1. List a test folder with a scoped client. Confirm that a write is denied.
2. If enabling writes, test with disposable files. Replacing a file requires
   its current ETag so a stale edit fails.
3. [Add a custom tool](blocs/agentbloc/CLI.md) for application-specific rules.
   Optional approvals for typed tools use a temporary queue.

An external AI provider can receive the content its client reads. Keep independent
backups and review the permissions of each account and tool.

## Choose a bloc

| Bloc | What it provides | Targets |
| --- | --- | --- |
| [Agentbloc](blocs/agentbloc/) | MCP gateway for file and application tools | Kubernetes |
| [Appbloc](blocs/appbloc/) | HTTP application hosting | Compose via CLI, Kubernetes, GKE, Cloud Run |
| [Dropbloc](blocs/dropbloc/) | Nextcloud file storage and sync | Kubernetes |
| [Sitebloc](blocs/sitebloc/) | Static and dynamic website hosting | Cloud Storage, Cloud Run |
| [Searchbloc](blocs/searchbloc/) | Meilisearch with persistent storage and backups | GKE |
| [Obsbloc](blocs/obsbloc/) | Prometheus, Grafana and Alertmanager | GKE |
| [Homebloc](blocs/homebloc/) | Home Assistant automation | Compose |
| [Guardbloc](blocs/guardbloc/) | AdGuard Home DNS filtering | Compose |
| [Streambloc](blocs/streambloc/) | Media library and streaming services | Compose |

<details>
<summary>See example deployments of Appbloc, Obsbloc and Searchbloc</summary>

![Appbloc example website](screenshots/appbloc_demo.png)
![Obsbloc monitoring dashboard](screenshots/obsbloc_demo.png)
![Searchbloc search interface](screenshots/searchbloc_demo.png)

</details>

## Project status

Cloudbloc is in alpha. The Appbloc CLI supports one stateless HTTP service
and keeps Cloud Run state locally. You configure credentials and access.
The [Terraform examples](examples/) cover the other blocs.

The next steps are to make it easier to build an image from a Git commit,
estimate costs, store Terraform state remotely and roll back a failed release.
AWS support and a lasting record of Agentbloc approvals are longer-term ideas.

## Operate and extend Cloudbloc

Start with the [catalog](blocs/) and [runtime boundaries](runtimes/).
Each Terraform implementation lives under `blocs/<product>/terraform/<target>`.
Keep deployment inputs private and pin modules to a reviewed release or commit.
See the [contribution guide](.github/CONTRIBUTING.md) for tests and conventions.

**Upgrading an existing installation?** Read the [migration guide](docs/catalog-migration.md)
before switching revisions. Preserve the existing backend and verify your plan.
See the [recovery checklist](docs/recovery/checklist.md), [Appbloc restore](docs/recovery/appbloc.md)
and [Dropbloc restore](docs/recovery/dropbloc.md).

[Contributing](.github/CONTRIBUTING.md) · [Apache 2.0](LICENSE)
