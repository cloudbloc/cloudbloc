# Cloudbloc CLI preview

You can use every [Terraform example](../examples/) directly. Choose this CLI
for offline previews, rendering or deployment commands on supported targets.
Only custom Terraform source edits need the parser in `requirements-customize.txt`.
Ordinary projects can skip `customize` and `lock`.

If you already have a `cloudbloc.lock`, moving the customization code changes
the CLI fingerprint. Review `cloudbloc upgrade --plan` in a project copy and
accept the reviewed upgrade before using the new CLI. Keep the original lock
and installation available for rollback.

## Try the offline plan from a fresh checkout

Start at the repository root on Linux with Python 3.10+. These commands
use a temporary copy of the sample and require no cloud credentials,
Docker daemon or Terraform installation.

```sh
export PATH="$PWD/cli:$PATH"
work=$(mktemp -d)
cp -R examples/appbloc/python "$work/orders"
cd "$work/orders"
cloudbloc init
cloudbloc add appbloc --health /healthz
cloudbloc env add local --local
cloudbloc env add pilot --project example-project
cloudbloc plan --env local --offline
cloudbloc plan --env pilot --offline
cloudbloc plan --env pilot --offline --json
```

Expect the same HTTP workload on port 8080 in both plans. The Cloud Run
preview reports private ingress, a missing registry and unknown cost.
Add [promotion settings](#promote-a-tested-source-image) to estimate usage.
The JSON plan leaves resource changes null until a connected Terraform
plan is reviewed. No provider or health endpoint is contacted.

Review warnings even on success. The CLI flags a default root probe,
regions absent from its [offline list](https://docs.cloud.google.com/run/docs/locations)
and explicit Dockerfile VOLUME instructions in the final stage or a named
parent. This is a source hint. Base image metadata, shell commands and
application writes may also require storage. Confirm the app is stateless.
Malformed settings, mutable images, incompatible state and estimates over
budget stop the plan. Connected plans reject deletes and replacements.

For a real deployment, configure the intended project, registry, API
ownership, credentials and state before publishing. Test the health path
locally, review the digest and Terraform changes, then verify access from
an authorized internal client. Keep the example project ID for offline use only.

## Standalone Kubernetes

Use [the offline walkthrough](../docs/runtimes/customization.md#standalone-monitoring-and-search)
to register Obsbloc or Searchbloc from a JSON file, preview the inputs
and render a private Terraform root. Use your own Terraform workflow for
deployment. Existing module callers need no migration.

## Local tooling

For local deployment use Docker Compose v2 or newer.
Run `./cli/cloudbloc doctor` to check Compose and daemon access.
`./cli/cloudbloc doctor --gcp` checks only that Terraform runs.
`./cli/install` links the CLI into ~/.local/bin without overwriting existing
commands. Keep the checkout in place and add ~/.local/bin to PATH.

For a disposable sample run `./cli/cloudbloc demo` and then
`./cli/cloudbloc demo --stop` in the same directory. It has a separate Compose
project and ignores cloudbloc.json. Use `demo --dry-run` to print the manifest.

## Use named environments

From an empty directory, preview one app on two runtimes without connecting to either:

```sh
cloudbloc init
cloudbloc add appbloc --demo
cloudbloc env add local --local
cloudbloc env add production --project example-project --region us-east1
cloudbloc plan --env local --offline
cloudbloc plan --env production --offline
```

Use your actual project ID when registering a real target. For an existing
gateway registration, add `cloudbloc env add gateway --k3s`. This selects
the project's single local K3s gateway. It does not switch clusters.
List targets with `cloudbloc env list`.

Profiles live in cloudbloc.json. Review project IDs before sharing that file.
After adding a profile, specify `--env NAME` on plan, render, publish, deploy,
down and rotate. Replace inline target flags in the examples below with
that option. Projects without profiles keep their original behavior.
For example, `cloudbloc deploy --env local` starts the local app.
Production still requires the usual plan and confirmation.

Each directory supports one Compose app, one K3s gateway and multiple
Cloud Run destinations. Give each Cloud Run environment a distinct GCP
project. The service account name is shared across regions of a project.
With the production profile above, add a second destination like this:

```sh
cloudbloc env add staging --project example-staging
cloudbloc plan --env staging --offline
cloudbloc render --env staging
```

Named Cloud Run destinations store Terraform files in
`.cloudbloc/targets/PROJECT_ID/gcp` and publication receipts alongside that
directory. Renaming a profile retains its state. Changing the project ID
selects a different destination and leaves the old resources in place.
Existing .cloudbloc/gcp state stays at that path for its original project.
Restore missing inputs from backup before retrying. Never point independent
states at the same service. Keep one operator per working directory.

All targets share app settings, overrides, the tested local build, and
promotion settings. GCS prefixes include project, region and service.
Separate prefixes alone provide no permission isolation. Use separate
directories and credentials if each target requires its own bucket or
deployment identity. Local Compose rollback stays local.

For CI, `cloudbloc doctor --env production --json` checks required tools
on PATH and exits nonzero for missing tools. It skips credentials, plugins,
network access and live state. The profile name grants no permissions.

Already have Terraform and a deployment pipeline? Use the
[Cloud Run module directly](../blocs/appbloc/terraform/cloud-run/).

### Reuse a Cloud Run runtime account

For a new profile with an existing user-managed account in the target
project, replace these example identifiers:

```sh
cloudbloc env add staging --project example-staging \
  --service-account orders-app@example-staging.iam.gserviceaccount.com
cloudbloc plan --env staging --offline
```

Use the account email only. The profile stores it in cloudbloc.json.
Do not supply a key. Appbloc leaves the account and its IAM grants with
the existing owner. Verify permissions separately. Offline checks validate
the address and project only. Without the flag, Appbloc manages a dedicated
account. The CLI refuses identity changes after rendering the target.

## Set up a private Agentbloc gateway

Use Cloudbloc for both app and gateway projects. From a fresh directory
with the CLI installed, replace the example hostname with a new subdomain.

```sh
cloudbloc init
cloudbloc add agentbloc --hostname agent.example.com
cloudbloc adapter add inventory --typed
cloudbloc inspect agentbloc --json
cloudbloc plan
```

These commands run locally. The generated inventory adapter uses synthetic
records. Edit its code and test under `cloudbloc-agentbloc/adapters/inventory/`.
Run `cloudbloc adapter test` to build images and test the adapters in isolated
Docker containers. The bundled Agentbloc CLI runs from this checkout.
You do not need a second CLI installation.

For Agentbloc, plan shows **offline intent**. Inspection reports local progress,
a suggested command as an argument list, and whether an operator is needed.
`verified_live` is false. A saved setup record cannot establish live health.
Stop for review when `suggested_command` is null. Keep operator credentials
outside agent environments.

After reviewing [requirements and recovery](../blocs/agentbloc/CLI.md#guided-deployment),
an operator runs `cloudbloc deploy`. This can issue credentials and create
infrastructure. The first rollout is disabled. Verify denial before enabling.

If both products are registered, specify one at a time, for example
`cloudbloc plan agentbloc` and `cloudbloc deploy appbloc`. Agentbloc targets
local K3s even if Appbloc uses Cloud Run. Registering both does not grant
access to the app or automatically wire their permissions together.

## Run an app from source

The deployment command is now `cloudbloc deploy`. Replace the old `up`
verb in scripts before upgrading. Existing project files still work.

Use a trusted project with a Dockerfile at its root, the default local Docker
builder with Buildx and a Compose version supporting `--wait-timeout`.
To try the [Python sample](../examples/appbloc/python/), put the CLI on
PATH with `export PATH="$PWD/cli:$PATH"` from the repository root and
change into `examples/appbloc/python`. In that directory or your own project run

```sh
cloudbloc init
cloudbloc add appbloc
cloudbloc deploy
```

- **init** creates cloudbloc.json for local use. Existing configuration is preserved.
- **add** derives a name from the directory and reads a single literal TCP
  port from EXPOSE in the final stage. The fallback is 8080. Set overrides
  during registration with `cloudbloc add appbloc --name notes --port 8000 --health /healthz`.
  Use an explicit port for dynamic or multiple ports. The default HTTP check
  is GET / and accepts 2xx or 3xx. Listen on all container interfaces.
- **deploy** builds the current source and starts the service on
  http://127.0.0.1:8080. Use `--local-port 8081` for another host port.
  To inspect the source configuration before building, run `cloudbloc plan`.
  Source mode prints a JSON summary. It does not run Docker during planning.

The build uses a temporary copy of your working directory, including untracked
files. Keep a .dockerignore for private files and dependencies. Cloudbloc
also omits .git, .cloudbloc, cloudbloc.json, common environment files, key
files, Terraform state and some cache directories. This filter cannot
identify every secret. Review the Dockerfile and context before building.

Repeat `cloudbloc deploy` after editing the app. A build failure leaves the
existing service alone. The CLI validates any saved release before building
and stages its replacement before starting Compose. If startup, HTTP
verification or publishing the release record fails after a
previous successful source deployment, the CLI attempts to restart that
release on its original port and returns a failure status. This requires
the previous local image and .cloudbloc/source-release.json. Expect a
brief interruption. Rollback covers the container and port only.

Use `cloudbloc down` in the same directory to remove the service and clear
the saved release, including after an unsuccessful first start. Local
images remain cached. Promote the release before running down.

For an opt-in live test, run `python3 cli/smoke_local.py` from the repository
root. This builds three sample images, tests an update and a failing health
check, verifies the restored HTTP response and removes the temporary Compose
project and labelled images. Docker may retain build cache.

## Override Appbloc settings

Keep project-specific changes in `overrides/appbloc.json` alongside the
directory's `cloudbloc.json`. For example, in the Python sample project
create this file with the following contents.

```json
{
  "health_path": "/healthz",
  "memory_mib": 1024
}
```

```sh
cloudbloc inspect appbloc
cloudbloc inspect appbloc --json
cloudbloc plan
cloudbloc deploy
```

The CLI reads built-in defaults, then cloudbloc.json, then the override.
Inspection shows each effective workload value and its source. It does
not contact Docker or GCP. Removing an override restores the underlying
setting on the next plan. Fields already in cloudbloc.json stay explicit.

Supported overrides are `memory_mib` (512, 1024 or 2048), `container_port`
(1–65535) and `health_path` (an HTTP path starting with /). Choose a port
and path that the image serves. The separate `--local-port` flag controls
the host binding. Both local and Cloud Run targets use the same settings.
Changing them requires a successful local source deployment before promotion.
Keep override files under version control and free of secrets.

### Edit the Cloud Run service

For labels, timeout and request concurrency, see the [service customization
walkthrough](../docs/runtimes/customization.md#customize-one-cloud-run-service).
This optional path adds a project-owned Terraform file, a three-way diff
and an explicit draft step when the upstream service changes. Standard
projects can continue with the existing lock and JSON settings.

## Review installed updates offline

After registering your workloads, run `cloudbloc lock` once and commit
`cloudbloc.lock` in your project. Keep the corresponding trusted checkout
revision available for rollback. After switching to a newer checkout, run:

```sh
cloudbloc upgrade --plan
cloudbloc upgrade
```

The first command is read-only. Its alias `cloudbloc diff --json` gives
automation the full component digests, a `changed` flag, Appbloc memory
defaults and the names of preserved overrides. For example, a change from
512 to 1024 MiB affects inherited memory. An explicit 2048 MiB override
still wins. Review the checkout diff separately for implementation changes.

The second command repeats the preview and asks you to type `upgrade`.
It rechecks the report and replaces only the lock. Review the project
diff and run your usual deployment plan separately. To decline, switch
back to the previous checkout. To undo an accepted update, restore both
the checkout and the matching lock.

The lock covers the shared CLI, Appbloc Cloud Run Terraform when registered,
and registered Agentbloc CLI, templates, gateway and deployment sources.
Adding a second bloc requires accepting its fingerprint. A mismatch blocks
add, adapter, plan, render, publish, deploy, rotate and down through this CLI.
Inspection still uses the installed code. Projects without a lock remain
unlocked, including if the file is deleted.

This check assumes a trusted installation. It does not fetch releases,
verify signatures, pin providers or images, or guard direct Terraform or
standalone Agentbloc commands. Project configuration, custom adapters and
state stay independent of the lock.

## Promote a tested source image

After a local deployment, add a top-level `promotion` object to cloudbloc.json alongside
`appbloc` and `gcp`. Keep `gcp` set to null so local commands stay local.

```json
{
  "promotion": {
    "repository": "apps",
    "state_bucket": "example-private-state",
    "usage": {
      "monthly_requests": 1000000,
      "active_seconds": 10000,
      "budget_usd": "2.00"
    }
  }
}
```

Only repository is required for source promotion. Use an existing private
Artifact Registry Docker repository in the target project and region.
[Configure Docker authentication](https://cloud.google.com/artifact-registry/docs/docker/authentication)
and grant the publisher write access. Omit state_bucket for local state.
Replace the example names before running these commands.

```sh
cloudbloc plan --offline --project example-project
cloudbloc deploy --project example-project
```

Deploy proposes uploading the last healthy linux/amd64 release, including its
image layers. Review the destination and type `publish` to approve. Local
source edits require another local deployment. The upload can incur storage charges
even if you later decline Terraform apply. Cloudbloc saves the returned
registry digest in the target workspace's published.json and reuses it for that image
and destination. If the registry copy was removed, remove that receipt
and publish again. Keep the workspace private and trusted.

To separate upload from infrastructure review, run
`cloudbloc publish --project example-project` first. Render and plan never
upload. They require a matching receipt for source projects, except for
offline previews. The Cloud Run prerequisites below still apply.

### Optional estimate and remote state

At the default 512 MiB, the example estimates USD 0.66 per month before
credits. Estimates use the resolved memory limit. Supply total
billable active instance-seconds across all instances, including startup.
The [Cloud Run request-based rates](https://cloud.google.com/run/pricing)
used for us-central1 are USD 0.000024 per vCPU-second, 0.0000025 per
GiB-second and 0.40 per million requests. Estimates round up to cents.
Other regions reject usage estimates. Omit usage to disable estimates.
An optional budget_usd blocks promotion when the estimate exceeds it.
Actual spend can exceed this amount. Logs, networking, registry, state
storage and other services are excluded.

Before the first render, select an existing private, versioned GCS bucket
with restricted object access. The [Terraform GCS backend](https://developer.hashicorp.com/terraform/language/backend/gcs)
locks state under `cloudbloc/PROJECT/REGION/APP`. Use one owner per prefix.
An empty prefix starts a new stack. Verify the intended state before apply.
Cloudbloc refuses backend changes in an existing workspace. Back up state
and migrate separately with Terraform before changing an established stack.

## Create a reusable project with a published image

From the repository root, put the CLI on your PATH and create a project directory.

```sh
export PATH="$PWD/cli:$PATH"
mkdir demo && cd demo
cloudbloc init --local
cloudbloc add appbloc --demo
cloudbloc deploy
```

Open http://127.0.0.1:8080 on the Docker host. Pick another port with
`cloudbloc deploy --local-port 8081`. Use `cloudbloc down` in that directory
to remove the local project. The demo is a pinned Nginx image.

For your own stateless HTTP app replace the add command with
`cloudbloc add appbloc --name hello --image "$IMAGE_DIGEST" --port 8080 --health /healthz`.
Use a trusted Linux image with a full registry path ending in @sha256 and
64 lowercase hex digits. Listen on all container interfaces at the selected port.
Use a health path returning HTTP 2xx or 3xx. Edit cloudbloc.json to change the
digest and repeat deploy. Keep secrets out of this file. Use one app per directory.

## Preview before connecting GCP

From the reusable project directory, run
`cloudbloc plan --offline --project example-project`. This reads cloudbloc.json
and prints the intended topology and cost drivers. It leaves the workspace
untouched and needs no credentials or Terraform. It cannot check drift,
actual costs or access. Use the connected plan below for resource changes.
Only stateless HTTP workloads are supported.

## Promote the same workload

```sh
cloudbloc render --project example-project --region us-central1
cloudbloc plan --project example-project --region us-central1
cloudbloc deploy --project example-project --region us-central1
```

Replace the project ID. Render generates standalone Terraform offline.
Plan and deploy require Terraform (tested on 1.17), Application Default Credentials,
billing, a Cloud Run compatible image, permission to create a service account,
act as that account and deploy Cloud Run. Enable IAM and Cloud Run APIs first
or pass --enable-apis consistently to all three commands in the one stack that
owns activation. For a cloud-only project use `cloudbloc init --gcp --project
example-project` in a new directory, then add and deploy without target flags.

Deploy shows the plan and asks for the project ID before applying that exact plan.
It blocks replacements and deletes. Cloud usage can incur charges. The service
uses internal ingress and a dedicated account. No public invocation grant is
created. Test invocation from an authorized internal client. A public URL,
identity setup for callers, DNS, managed data and automated rollback are outside
this preview. Usage estimates are optional and do not enforce billing limits.

Back up the entire .cloudbloc directory privately before upgrades, including local state and
provider lock file. Keep one operator per directory. The CLI regenerates
Terraform from the checkout, so review upgrades first. For manual control,
copy the whole directory and use standard Terraform with the same state.
To retire a cloud service, review deletion protection, shared API ownership
and a Terraform destroy plan manually. Never discard the directory to undeploy.
