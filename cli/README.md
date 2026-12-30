# Cloudbloc CLI preview

Use a trusted Linux checkout with Python 3.10+ and Docker Compose v2 or newer.
Run `./cli/cloudbloc doctor` to check Compose and daemon access.
`./cli/cloudbloc doctor --gcp` checks only that Terraform runs.
`./cli/install` links the CLI into ~/.local/bin without overwriting existing
commands. Keep the checkout in place and add ~/.local/bin to PATH.

For a disposable sample run `./cli/cloudbloc demo` and then
`./cli/cloudbloc demo --stop` in the same directory. It has a separate Compose
project and ignores cloudbloc.json. Use `demo --dry-run` to print the manifest.

## Run an app from source

Use a trusted project with a Dockerfile at its root, the default local Docker
builder with Buildx and a Compose version supporting `--wait-timeout`.
To try the [Python sample](../examples/appbloc/python/), put the CLI on
PATH with `export PATH="$PWD/cli:$PATH"` from the repository root and
change into `examples/appbloc/python`. In that directory or your own project run

```sh
cloudbloc init
cloudbloc add appbloc
cloudbloc up
```

- **init** creates cloudbloc.json for local use. Existing configuration is preserved.
- **add** derives a name from the directory and reads a single literal TCP
  port from EXPOSE in the final stage. The fallback is 8080. Set overrides
  during registration with `cloudbloc add appbloc --name notes --port 8000 --health /healthz`.
  Use an explicit port for dynamic or multiple ports. The default HTTP check
  is GET / and accepts 2xx or 3xx. Listen on all container interfaces.
- **up** builds the current source and starts the service on
  http://127.0.0.1:8080. Use `--local-port 8081` for another host port.
  To inspect the source configuration before building, run `cloudbloc plan`.
  Source mode prints a JSON summary. It does not run Docker during planning.

The build uses a temporary copy of your working directory, including untracked
files. Keep a .dockerignore for private files and dependencies. Cloudbloc
also omits .git, .cloudbloc, cloudbloc.json, common environment files, key
files, Terraform state and some cache directories. This filter cannot
identify every secret. Review the Dockerfile and context before building.

Repeat `cloudbloc up` after editing the app. A build failure leaves the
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

## Promote a tested source image

After local up, add a top-level `promotion` object to cloudbloc.json alongside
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
cloudbloc up --project example-project
```

Up proposes uploading the last healthy linux/amd64 release, including its
image layers. Review the destination and type `publish` to approve. Local
source edits require another local up. The upload can incur storage charges
even if you later decline Terraform apply. Cloudbloc saves the returned
registry digest in .cloudbloc/published.json and reuses it for that image
and destination. If the registry copy was removed, remove that receipt
and publish again. Keep the workspace private and trusted.

To separate upload from infrastructure review, run
`cloudbloc publish --project example-project` first. Render and plan never
upload. They require a matching receipt for source projects, except for
offline previews. The Cloud Run prerequisites below still apply.

### Optional estimate and remote state

The example estimates USD 0.66 per month before credits. Supply total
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
cloudbloc up
```

Open http://127.0.0.1:8080 on the Docker host. Pick another port with
`cloudbloc up --local-port 8081`. Use `cloudbloc down` in that directory
to remove the local project. The demo is a pinned Nginx image.

For your own stateless HTTP app replace the add command with
`cloudbloc add appbloc --name hello --image "$IMAGE_DIGEST" --port 8080 --health /healthz`.
Use a trusted Linux image with a full registry path ending in @sha256 and
64 lowercase hex digits. Listen on all container interfaces at the selected port.
Use a health path returning HTTP 2xx or 3xx. Edit cloudbloc.json to change the
digest and repeat up. Keep secrets out of this file. Use one app per directory.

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
cloudbloc up --project example-project --region us-central1
```

Replace the project ID. Render generates standalone Terraform offline.
Plan and up require Terraform (tested on 1.17), Application Default Credentials,
billing, a Cloud Run compatible image, permission to create a service account,
act as that account and deploy Cloud Run. Enable IAM and Cloud Run APIs first
or pass --enable-apis consistently to all three commands in the one stack that
owns activation. For a cloud-only project use `cloudbloc init --gcp --project
example-project` in a new directory, then add and up without target flags.

Up shows the plan and asks for the project ID before applying that exact plan.
It blocks replacements and deletes. Cloud usage can incur charges. The service
uses internal ingress and a dedicated account. No public invocation grant is
created. Test invocation from an authorized internal client. A public URL,
identity setup for callers, DNS, managed data and automated rollback are outside
this preview. Usage estimates are optional and do not enforce billing limits.

Back up .cloudbloc/gcp privately before upgrades, including local state and
provider lock file. Keep one operator per directory. The CLI regenerates
Terraform from the checkout, so review upgrades first. For manual control,
copy the whole directory and use standard Terraform with the same state.
To retire a cloud service, review deletion protection, shared API ownership
and a Terraform destroy plan manually. Never discard the directory to undeploy.
