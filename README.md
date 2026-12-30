# Cloudbloc

Give an AI assistant scoped access to your own Nextcloud files with
[Agentbloc](blocs/agentbloc/) and [Dropbloc](blocs/dropbloc/).
Or run an HTTP service locally and carry the same pinned image to private Cloud Run.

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

## Connect an assistant to private files

The demo above runs only Nginx. For file access, deploy [Nextcloud](blocs/dropbloc/)
and follow the [Agentbloc Kubernetes guide](blocs/agentbloc/). Start with a
dedicated account, a dedicated Cloudflare Access application and read-only tools.

1. List a test folder with a scoped client. Confirm that a write is denied.
2. If enabling writes, test with disposable files. Replacing a file requires
   its current ETag so a stale edit fails.
3. [Add a custom tool](blocs/agentbloc/CLI.md) for application-specific rules.
   Optional approvals for typed tools use a temporary queue.

An external AI provider can receive the content its client reads. Keep independent
backups and review the permissions of each account and tool.

## Choose a deployment target

| Product | Supported targets |
| --- | --- |
| [Agentbloc](blocs/agentbloc/) · [Dropbloc](blocs/dropbloc/) | Kubernetes |
| [Appbloc](blocs/appbloc/) | Docker Compose via CLI, Kubernetes, GKE, Cloud Run |
| [Sitebloc](blocs/sitebloc/) | Cloud Storage, Cloud Run |
| [Searchbloc](blocs/searchbloc/) · [Obsbloc](blocs/obsbloc/) | GKE |
| [Homebloc](blocs/homebloc/) · [Guardbloc](blocs/guardbloc/) · [Streambloc](blocs/streambloc/) | Docker Compose |

Browse the [catalog](blocs/catalog.json), [runtime descriptions](runtimes/),
[foundations](foundations/), [GCP helpers](modules/gcp/) and [examples](examples/).
Keep backend settings, credentials and deployment values private.

**Upgrading an existing installation?** Read the [migration guide](docs/catalog-migration.md)
before switching revisions. Preserve the existing backend and verify your plan.
See the [recovery checklist](docs/recovery/checklist.md), [Appbloc restore](docs/recovery/appbloc.md)
and [Dropbloc restore](docs/recovery/dropbloc.md).

[Contributing](.github/CONTRIBUTING.md) · [Apache 2.0](LICENSE)
