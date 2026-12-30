# Cloudbloc CLI preview

Use a trusted Linux checkout with Python 3.10+ and Docker Compose v2 or newer.
Run `./cli/cloudbloc doctor` to check Compose and daemon access.
`./cli/cloudbloc doctor --gcp` checks only that Terraform runs.
`./cli/install` links the CLI into ~/.local/bin without overwriting existing
commands. Keep the checkout in place and add ~/.local/bin to PATH.

For a disposable sample run `./cli/cloudbloc demo` and then
`./cli/cloudbloc demo --stop` in the same directory. It has a separate Compose
project and ignores cloudbloc.json. Use `demo --dry-run` to print the manifest.

## Create a reusable project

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
this preview. No automated budget guard is provided.

Back up .cloudbloc/gcp privately before upgrades, including local state and
provider lock file. Keep one operator per directory. The CLI regenerates
Terraform from the checkout, so review upgrades first. For manual control,
copy the whole directory and use standard Terraform with the same state.
To retire a cloud service, review deletion protection, shared API ownership
and a Terraform destroy plan manually. Never discard the directory to undeploy.
