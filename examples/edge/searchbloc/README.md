# Private Searchbloc demo

This example targets an existing Kubernetes cluster such as K3s. It needs
a default dynamic StorageClass or a supplied `storage_class`. The root
creates one protected 2 GiB claim and optionally a second snapshot claim.
A storage provider may charge for these. No ingress, cloud account, DNS,
Obsbloc deployment or public endpoint is required.

## Prepare

Use a dedicated namespace called `searchbloc-demo` and an existing Secret
named `searchbloc-key` with field `MEILI_MASTER_KEY`. Create them through
your normal platform workflow. Use a randomly generated master key of at
least 32 bytes. Never put the key in Terraform inputs. Use a private state
backend for team operation.

From this example directory set `TF_VAR_context` to the reviewed context
in your default kubeconfig and `TF_VAR_image` to a trusted Meilisearch image
reference ending in `@sha256:` and its 64 hexadecimal digest. The image must
support non-root execution and the configuration in the
[module](../../../blocs/searchbloc/terraform/kubernetes/). For other
kubeconfig paths use the same file with Terraform and kubectl.

```sh
terraform init
terraform validate
terraform plan -out=demo.tfplan
```

Review the context, image, storage class, resource limits and changes
before applying. Protect the saved plan like state. For an optional second
claim, set `TF_VAR_enable_snapshots=true` before planning. A local-path
volume stays on its node. Check volume permissions and available space.

## Verify a reviewed deployment

The following commands change the selected cluster. Run only on your
dedicated demo after approval.

```sh
terraform apply demo.tfplan
kubectl --context "$TF_VAR_context" -n searchbloc-demo rollout status deployment/searchbloc
kubectl --context "$TF_VAR_context" -n searchbloc-demo port-forward --address 127.0.0.1 service/searchbloc 17700:7700
```

In another terminal verify the forward is yours. Pipe a short-lived demo
key to the script on stdin from a trusted secret manager. The example
below uses a hidden prompt. The key needs index creation, document writes,
task reads and search for `searchbloc-demo`. Use only a disposable demo
index. Seeding can replace documents with IDs `board` and `boots`.

```sh
python3 -c 'import getpass; print(getpass.getpass("Demo API key: "))' | python3 smoke.py --seed
```

The client checks health and anonymous denial before using the key,
waits for indexing and searches for a snowboard. Stop the forward after
testing. Confirm a second plan has no changes. After an approved demo
restart or restore, re-establish the forward and repeat the command
**without** `--seed` to check persistence. Never seed a recovery test.

The module's [recovery procedure](../../../blocs/searchbloc/terraform/kubernetes/)
covers snapshots and importing to a new instance. Turning off an existing
snapshot claim or destroying this example will encounter the PVC deletion
guard. Review retention separately. Deleting a namespace can still delete
its claims. This example has offline tests only.
