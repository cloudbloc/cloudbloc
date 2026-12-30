# Cloudbloc

**Build locally. Run in your own cloud. Keep control of the infrastructure.**

Cloudbloc is an open-source collection of building blocks for running services
on your own hardware or cloud account. Each **bloc** packages one capability,
such as hosting an app, searching documents or giving an AI assistant access
to files.

Start with [Appbloc](cli/) to try an app locally before paying for cloud
infrastructure. Or pair [Agentbloc](blocs/agentbloc/) with
[Dropbloc](blocs/dropbloc/) to let an assistant work with Nextcloud files
without giving it a shell on your server.

[Vision](#the-vision-behind-saas-as-code) · [How it works](#how-it-works) · [Catalog](#choose-a-bloc) · [Roadmap](#roadmap)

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

## The vision behind SaaS-as-Code

A team needs search inside its app. It can subscribe to a hosted search API,
or it can run Meilisearch itself. The second option sounds simple until someone
has to configure storage, service accounts, backups and a way to recover the index.

**SaaS-as-Code** is the idea behind Cloudbloc. Capture those recurring operational
decisions in a reusable, versioned module. With [Searchbloc](blocs/searchbloc/),
you can inspect how the index is stored and how backups reach Cloud Storage
before you deploy anything. You can also change those decisions in your own code.

The goal is to make a small team as quick to get started on its own infrastructure
as it would be with a hosted service. Experiment on hardware you already have.
Move the workloads that need cloud capacity or availability when it makes sense.
Keep the code, data and recovery process under your control.

Self-hosting comes with work. You own upgrades, access policies, operating costs
and restore tests. The project aims to make that work repeatable and visible.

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

### Appbloc · From a laptop to Cloud Run

```mermaid
flowchart TD
    A["cloudbloc.json · image digest, port, health path"]
    A --> B["Docker Compose"]
    A --> C["Generated Terraform"]
    B --> D["Loopback HTTP service"]
    C --> E["Review plan and approve"]
    E --> F["Private Cloud Run service"]
    E --> G["Runtime service account"]
```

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

Both previews use the same image digest. Locally, Docker publishes a port on
loopback. Cloud Run uses internal ingress, a dedicated identity and a startup
probe. The offline preview shows the proposed setup. A [connected plan](cli/) checks
actual infrastructure. Moving a database or copying local files is a separate
operation.

### Agentbloc · Give an assistant a specific job

Suppose you ask an assistant to summarize a folder of project notes.
The client calls a tool through the Model Context Protocol (MCP).
The gateway routes the call to a configured adapter, and the adapter
uses its own credentials to fetch files.

```mermaid
flowchart TD
    A["AI client"] --> B["Cloudflare Access"]
    B --> C["Tunnel"]
    C --> D["Agentbloc gateway"]
    D --> E["Files adapter"]
    E --> F["Nextcloud"]
    D --> G["Custom adapter"]
    G --> H["Your application"]
```

The client authenticates to Access and the gateway. The Nextcloud app
password stays with the files adapter. A custom adapter can expose a narrow
action such as adding a task while keeping database credentials inside your app.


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

## Roadmap

**Today · Alpha.** The Appbloc CLI supports one stateless HTTP service.
The [Terraform examples](examples/) cover the wider catalog. The CLI keeps
Cloud Run state locally, and operators configure credentials and access.

**Next · From a Git commit to a reviewed release.** Build and publish an
immutable image, estimate costs, keep state in the user's cloud account,
verify access and health, and roll back a failed release.

**Longer term · One deployment workflow across providers.** Prove the
workflow on GCP, extend it to AWS and let teams delegate specific operations
through Agentbloc with approvals and durable audit history.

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
