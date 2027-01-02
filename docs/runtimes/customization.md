# Customizing a bloc across upgrades

Keep project decisions in the consuming repository. Choose the smallest
boundary that owns the change.

| Need | Owner and interface | Upgrade behavior |
|---|---|---|
| Change Appbloc memory or HTTP settings | Project's `overrides/appbloc.json` | Revalidate the explicit values and inherit defaults for omitted fields. |
| Use existing infrastructure | Caller supplies a documented [binding](contracts.v1.json), such as a Searchbloc claim or an Appbloc runtime account | The caller maintains the external resource. Review changes in lifecycle or access separately. |
| Add behavior | Compose outputs and inputs in the caller's root, or package a custom [Agentbloc adapter](../../blocs/agentbloc/CLI.md) | Upgrade the product independently and retest the integration against its contract. |
| Replace the implementation | Today a Terraform caller can pin its own module source. The CLI supports the Cloud Run service edits below. | The owner maintains the replaced code and reviews upstream fixes. Other components can still advance. |

## Try a field override today

From a checkout, use a temporary project with the [sample app](../../examples/appbloc/python).
These commands do not deploy or contact providers.

```sh
export PATH="$PWD/cli:$PATH"
work=$(mktemp -d)
cp -R examples/appbloc/python "$work/orders"
cd "$work/orders"
cloudbloc init
cloudbloc add appbloc --health /healthz
cloudbloc env add local --local
cloudbloc env add pilot --project example-project
mkdir overrides
printf '%s\n' '{"memory_mib":2048}' > overrides/appbloc.json
cloudbloc lock
cloudbloc inspect appbloc --json
cloudbloc plan --env local --offline --json
cloudbloc plan --env pilot --offline --json
```

Both previews should resolve 2048 MiB. Inspection shows the source of each field.
Precedence is built-in default, then `cloudbloc.json`, then the override.
Only `memory_mib`, `container_port` and `health_path` are editable here.
All profiles share those fields. A port override must match the listening
application. Changing a profile selects a destination without moving state.

If a later release raises the default from 512 to 1024 MiB, this project
stays at 2048. Removing that key restores the project value or, if omitted,
the new default. An unsupported key or invalid value stops upgrade review.
Keep the old pin and lock until the project has migrated.

## Review an installed CLI update

1. Commit non-secret project settings, overrides and `cloudbloc.lock`.
   Keep the old CLI revision available. Record `cloudbloc inspect appbloc --json`
   for the current installation in a private review workspace.
2. In an isolated copy of the project, select the candidate CLI checkout.
   Run `cloudbloc diff --json` or `cloudbloc upgrade --plan`. Compare the
   candidate inspection with the original. Review changed defaults, explicit
   values, release notes and the actual source diff.
3. If the bundle changed, review and run `cloudbloc upgrade` in that copy.
   Confirmation replaces only the lock. A stale lock blocks even offline plans.
   Repeat the previews above, run downstream tests and review the project diff.
   Discard the copy if checks fail.
4. For a real rollout, verify the intended backend, workspace and identities.
   Require a fresh Terraform plan against the correct state. For a refactor,
   expect zero resource changes. Investigate any replacement, exposure or
   storage change separately. Keep rollback artifacts and a private state
   backup before approved changes.

The [lock](../../cli/lockfile.py) fingerprints installed CLI and registered
component files and records the Appbloc memory default. It does not download
updates, pin every Terraform dependency or cover project files. Changing
2048 to 1024 under the same key can leave the component diff unchanged.
Keep the project diff and both effective configurations in review.

## Reviewing a contract change

Review one product and runtime at a time against the downstream revision.
Use the [catalog](../../blocs/catalog.json) to identify the actual release unit.
For example, both Searchbloc targets share a release. Appbloc targets are
released separately. A package version alone cannot establish compatibility.

| Candidate change | Downstream decision |
|---|---|
| Optional input with unchanged default behavior | Keep existing values. Check an unchanged consumer and an opt-in consumer. |
| New default or different resource behavior | Compare inherited and explicit settings. Review the plan even when the interface names match. |
| Narrower validation, removed input or changed output meaning | Stop affected consumers. Keep the last compatible pin until a migration and contract tests pass. |
| Change of backend, resource address, access boundary or ownership | Require a separate migration review, including rollback. A matching field name cannot authorize a transfer. |

## Customize one Cloud Run service

Use this when labels, request timeout or concurrency need to differ from
upstream. The standard CLI and JSON overrides work without the HCL parser.
For this feature, run the following from the checkout with Git, Python 3.10+
and venv available. Use the same virtual environment for subsequent commands.

```sh
export PATH="$PWD/cli:$PATH"
work=$(mktemp -d)
python3 -m venv "$work/tools"
. "$work/tools/bin/activate"
python3 -m pip install -r cli/requirements-customize.txt
cp -R examples/appbloc/python "$work/orders"
cd "$work/orders"
cloudbloc init
cloudbloc add appbloc --health /healthz
cloudbloc env add pilot --project example-project
cloudbloc customize appbloc --target cloud-run
cloudbloc inspect appbloc --json
```

In an existing Appbloc project, start with the customize command after
reviewing any pending bundle update. It creates or updates `cloudbloc.lock`
and creates `overrides/appbloc/cloud-run/service.tf` without overwriting an
existing file. Only that file is editable in this directory. All Cloud Run
profiles use it. Local Compose still uses the shared workload settings.

Edit the existing resource in place. Add the first line at the resource
level and the last two inside its existing `template` block.

```hcl
labels = { team = "orders" }

# Inside template
timeout                          = "120s"
max_instance_request_concurrency = 40
```

Use literal strings for labels, whole seconds from 1 to 3600 and integer
concurrency from 1 to 1000. Leave the existing resource name, references
and other fields intact. Review custom Terraform as executable code.
Never put credentials or identifying deployment values in examples or
review output. Diffs contain actual source lines.

```sh
cloudbloc inspect appbloc --json
cloudbloc diff --json
cloudbloc plan --env pilot --offline --json
cloudbloc upgrade
```

The last command asks for approval to record the reviewed digest. Commit
the lock, project configuration and service together. The lock includes
the original service text, its SHA-256 and the installed component digest.
Schema 1 remains readable. Customization opts into schema 2. Keep the
matching CLI and lock together when rolling back.

### Bring in a later release

1. Start with the service and lock committed on a review branch. Install a
   trusted candidate checkout, including its optional dependencies.
2. Run `cloudbloc upgrade --plan`. The preview shows local and upstream
   changes against the original, then the proposed result against the new
   upstream. Git merges text. Check the result even for clean merges.
3. If the upstream service changed, run `cloudbloc upgrade --stage` and
   confirm. This writes the candidate to the working tree. Your Git index,
   lock and deployment stay unchanged. Resolve any conflict markers in
   `service.tf` using your editor. Review `git diff` and rerun the preview.
4. Run `cloudbloc upgrade` to accept the reviewed service and update the
   lock. Repeat the offline plan and tests. Commit the changes to your PR.
   Deployment remains a separate action with a fresh plan and approval.

To abandon a draft, save any wanted edits, restore the committed service,
remove only the local receipt `.cloudbloc/service-upgrade.json` and return
to the previous CLI. To select stock Terraform again, run
`cloudbloc customize appbloc --target cloud-run --reset`. Your copy stays
on disk. Run customize again to reactivate the copy. If upstream advanced
while it was inactive, commit the reactivated lock and service, then run
`cloudbloc upgrade --plan`. The same review steps above use the original
base. Cloud Run rendering stays blocked until you accept the upgrade.

### Automation and verification

- Use `inspect appbloc --json` for the selected source, allowed attributes,
  resolved settings and digest. Use `diff --json` for `requires_review`,
  `next_action`, the three diffs and the service compatibility result.
  A conflict is a successful preview of a blocked upgrade. Check
  `service.compatible` and `service.merge_status` before continuing.
- Treat output as private. Never automatically confirm a prompt. The
  offline plan cannot determine live resource changes. A custom plan with
  unknown protected fields or unexpected addresses stops before apply.
- Generated Terraform stays in the existing workspace. If the renderer
  reports unmanaged or edited files, preserve the workspace and compare
  with the prior revision before retrying. Never delete state or provider
  locks to clear an error. Use one operator per directory.
- Run `python3 -m unittest discover -s cli` in the checkout with the optional
  dependencies installed. Catalog CI also rehearses the old module layout,
  split module and customized service with a mock provider. No live plan
  or account is needed for those checks.

## Standalone monitoring and search

Use one project per Kubernetes workload. Start at the repository root.
This example uses a synthetic image digest and needs only Python.

```sh
export PATH="$PWD/cli:$PATH"
inputs="$PWD/cli/examples/searchbloc.json"
work=$(mktemp -d)
cd "$work"
cloudbloc init
cloudbloc add searchbloc --inputs "$inputs"
cloudbloc plan --offline
cloudbloc render
```

For monitoring, use [obsbloc.json](../../cli/examples/obsbloc.json) and
`cloudbloc add obsbloc --inputs "$inputs"` in a fresh directory.
The CLI copies the input values into `cloudbloc.json`. Edit that file
after registration. Use `cloudbloc inspect obsbloc --json` to inspect
the selected module inputs and the active Terraform source.

| Product | Supply in your own project | Optional project override |
|---|---|---|
| [Obsbloc](../../blocs/obsbloc/terraform/kubernetes/) | Namespace, Grafana admin Secret name and pinned images. Metrics are temporary unless you specify an existing claim. | Set `retention_hours` in `overrides/obsbloc.json`. |
| [Searchbloc](../../blocs/searchbloc/terraform/kubernetes/) | Namespace, key Secret reference, dedicated data claim and pinned image. Scheduled snapshots need a separate claim. | Set `resources` in `overrides/searchbloc.json` with CPU and memory requests and limits. |

Use real, reviewed image digests before planning a deployment. The examples
use `example.invalid`. Provide Secret references only. Keep project inputs,
previews and state private. The offline preview cannot check cluster access,
available storage or the existence of your references.

### Edit and upgrade a deployment

Most changes need only the module inputs. To edit the Deployment itself,
install the same [optional parser](#customize-one-cloud-run-service) and run
the following in the project.

```sh
cloudbloc customize searchbloc --target kubernetes
# Edit overrides/searchbloc/kubernetes/main.tf
cloudbloc diff
cloudbloc upgrade
cloudbloc render
```

For example, add `min_ready_seconds = 12` beside `replicas = 1` inside the
Deployment's `spec`. The CLI also accepts literal `revision_history_limit`
and `progress_deadline_seconds` in that block. The Service stays internal.
The module retains its single replica, security settings and volume wiring.
Use the same [preview and draft steps](#bring-in-a-later-release) to
review upstream changes. Without a custom file, `cloudbloc lock` opts in
to reviewing installed updates.

### Terraform handoff

`render` writes a standalone root under `.cloudbloc/kubernetes/<product>`.
It never initializes providers or contacts a cluster. The root calls the
catalog module and references existing storage. The separate Searchbloc
example under `examples/edge` creates storage. Keep existing deployments
on their original roots, backends and addresses.

For a new installation use your own Terraform review workflow. Select an
explicit trusted kubeconfig path and context for each plan. Keep one state
per cluster and workload. Back up local state separately or put the generated
module in your existing Terraform root and use its backend. A new checkout
does not recover state. Never point a fresh state at an existing deployment.
The CLI refuses changes to identities, claims and Secret references in a
rendered workspace. Treat these as separate migrations.

```sh
root=.cloudbloc/kubernetes/searchbloc
terraform -chdir="$root" init
terraform -chdir="$root" validate
terraform -chdir="$root" plan -var="kubeconfig=$KUBECONFIG" -var="context=$CONTEXT"
```

Inspect the actual plan and your cluster selection. Terraform owns the
connected plan and apply. The standalone CLI has no deploy or destroy
command. Snapshot imports require a separate recovery procedure.

### Adding a target

Start with an independently usable Terraform module. For standalone Kubernetes, register
its Deployment name, input checks, overridable fields and fixed bindings in
[kube_inputs.py](../../cli/kube_inputs.py). [targets.py](../../cli/targets.py)
uses that registration to select the module and its editable file.
A project can only select a registered target. Keep product-specific input
and ownership rules beside the relevant runtime. Reuse the existing lock,
file manifest, Git merge and review code. Add a fixture and a mock upgrade
test that proves an unchanged consumer has no resource changes.
