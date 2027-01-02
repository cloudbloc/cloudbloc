# Customizing a bloc across upgrades

Keep project decisions in the consuming repository. Choose the smallest
boundary that owns the change.

| Need | Owner and interface | Upgrade behavior |
|---|---|---|
| Change Appbloc memory or HTTP settings | Project's `overrides/appbloc.json` | Revalidate the explicit values and inherit defaults for omitted fields. |
| Use existing infrastructure | Caller supplies a documented [binding](contracts.v1.json), such as a Searchbloc claim or an Appbloc runtime account | The caller maintains the external resource. Review changes in lifecycle or access separately. |
| Add behavior | Compose outputs and inputs in the caller's root, or package a custom [Agentbloc adapter](../blocs/agentbloc/CLI.md) | Upgrade the product independently and retest the integration against its contract. |
| Replace the implementation | Today a Terraform caller can pin its own module source. CLI support is proposed below. | The owner maintains the replaced code and reviews upstream fixes. Other components can still advance. |

## Try a field override today

From a checkout, use a temporary project with the [sample app](../examples/appbloc/python).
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

The [lock](../cli/lockfile.py) fingerprints installed CLI and registered
component files and records the Appbloc memory default. It does not download
updates, pin every Terraform dependency or cover project files. Changing
2048 to 1024 under the same key can leave the component diff unchanged.
Keep the project diff and both effective configurations in review.

## Reviewing a contract change

Review one product and runtime at a time against the downstream revision.
Use the [catalog](../blocs/catalog.json) to identify the actual release unit.
For example, both Searchbloc targets share a release. Appbloc targets are
released separately. A package version alone cannot establish compatibility.

| Candidate change | Downstream decision |
|---|---|
| Optional input with unchanged default behavior | Keep existing values. Check an unchanged consumer and an opt-in consumer. |
| New default or different resource behavior | Compare inherited and explicit settings. Review the plan even when the interface names match. |
| Narrower validation, removed input or changed output meaning | Stop affected consumers. Keep the last compatible pin until a migration and contract tests pass. |
| Change of backend, resource address, access boundary or ownership | Require a separate migration review, including rollback. A matching field name cannot authorize a transfer. |

## Proposed contract for replacing one target

This section defines acceptance criteria for a future Appbloc Cloud Run
implementation. There is no CLI replacement flag today.

- **Scope.** Select by product and runtime. Default to the pinned upstream
  module. Record the base revision, selected project-relative source and
  content digest in the review. Refuse missing sources, links escaping the
  project and unreviewed changes. Never fall back silently.
- **Ownership.** The caller owns the replacement. Keep provider credentials,
  backend, module label, input mapping and state outside it. Keep the current
  [Cloud Run interface](../blocs/appbloc/terraform/cloud-run/variables.tf)
  and [internal URI](../blocs/appbloc/terraform/cloud-run/outputs.tf).
  Verify access, deletion protection, runtime identity and health semantics
  with behavioral tests. Matching Terraform labels alone is insufficient.
- **Downstream update.** Compare the pinned base to the new upstream source
  and separately compare the base to the project copy. Show both differences.
  If upstream changes a replaced component, flag it for review, including
  security fixes. Keep the project copy unchanged. Its owner can port the
  fix, rebase explicitly or switch back after review. Block incompatible
  changes until the owner migrates or retains the prior revision.
- **Rendering.** All inspection, planning and deployment paths must select
  the same source and resolved inputs. Treat generated files as disposable
  only when ownership is known. The current [renderer](../cli/cloud_run.py)
  writes present files and can leave retired files behind. Stage a clean
  render, detect unmanaged files and preserve backend metadata, provider
  locks and state. Never patch a generated directory as an override.
- **Build isolation.** Keep project-owned infrastructure code and metadata
  out of the [application build context](../cli/build.py). Test with a Dockerfile
  that copies the entire context. The existing override filter covers only
  `overrides/appbloc.json` inside the overrides directory.
- **Proof before release.** An unchanged copy must plan with the same
  addresses and zero resource changes. Test repeat renders, an unrelated
  upstream fix, a conflicting change, rejected input, an edited file after
  review and switching back without deleting user files. Bind approval to
  the exact project, source, resolved configuration and plan. Treat custom
  Terraform as executable code and review it before giving it credentials.

A runtime change or ownership transfer needs its own migration plan.
An upgrade cannot safely infer how to move a database, credentials or traffic.
