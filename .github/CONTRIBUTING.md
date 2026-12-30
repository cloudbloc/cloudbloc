# Contributing to Cloudbloc

Thanks for helping build Cloudbloc!

## Ground rules
- Use Conventional Commits with bloc scope: e.g. `feat(searchbloc): ...`, `fix(obsbloc): ...`
- Run `terraform fmt` / `terraform validate` before pushing
- Update bloc READMEs when inputs/outputs change
- Small PRs > large PRs

## Setup
- Use Python 3.10+ and run `python3 -B -m unittest discover -s cli`.
- Use Terraform with mock provider support for catalog tests. Provider downloads
  need registry access or a local mirror. No running cluster is required.

## Pull requests
- Open against `main`
- Include a short rationale + testing notes
- If your change affects users, add docs/changelog entry

## Releases
- Managed by release-please (manifest). Tags like `searchbloc-vX.Y.Z` are created automatically.

## Terraform layout

Keep inputs in variables.tf, exported values in outputs.tf and provider
requirements in versions.tf. Keep backend and provider configuration at
deployment roots. Put resources and locals in main.tf or a cohesive file
named for the responsibility. Preserve resource addresses when moving code.
Copy the entire module when staging Terraform. Run `bash tests/catalog.sh`
before opening a PR and check refreshed plans privately before deployment.
