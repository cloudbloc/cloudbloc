# Searchbloc on GKE

This [Terraform example](main.tf) runs Meilisearch and a browser UI on an
existing GKE cluster. For a standalone cluster or the private backup profile,
use the [Kubernetes examples](../../edge/searchbloc/).

## Review the deployment

1. Use Terraform 1.7+ and follow the [GCS backend steps](../../README.md).
   Check the project, region, cluster and namespace in [variables.tf](variables.tf).
   Review the module release pinned in `main.tf`. This root sets the application
   name to `searchbloc` and storage to `5Gi` directly.
2. Provide the master key privately and protect the Terraform state and plan.
   Review storage, backup permissions and existing routes before applying.
   Terraform deploys the service. Import sample documents separately.
3. Treat the UI's `public_search_key` as public. For an approved public demo,
   use an expiring [search-only key](https://www.meilisearch.com/docs/resources/self_hosting/security/master_api_keys)
   limited to the `products` index. Restrict ingress separately. The UI proxy
   can forward API requests beyond search.

## Load the sample privately

Use a fresh test installation. Importing the [500 demo products](assets/products_seed_500_clean.json)
can replace documents with matching IDs. Never send credentials to the public demo.

From the selected cluster's operator terminal, check the context and namespace,
then keep this loopback forward running. Stop if the port is already in use.

```sh
kubectl --context "$CONTEXT" -n "$NAMESPACE" port-forward --address 127.0.0.1 deployment/searchbloc 17700:7700
```

In another terminal, run the following Bash commands from this example directory.
Use a temporary provisioning key limited to the test index with permissions
to create it, update settings, add documents, check tasks and search. Keep shell tracing off.
The helper supplies the header on stdin and always uses the local forward.

```bash
read -rs -p 'Temporary provisioning key: ' key
printf '\n'
searchbloc_request() {
  local path=$1
  shift
  printf 'Authorization: Bearer %s\n' "$key" |
    curl -q --noproxy '*' --fail --silent --show-error --header @- \
      --header 'Content-Type: application/json' "http://127.0.0.1:17700/$path" "$@"
}

searchbloc_request indexes --data '{"uid":"products","primaryKey":"id"}'
```

Index creation, settings and imports return [asynchronous tasks](https://www.meilisearch.com/docs/capabilities/indexing/tasks_and_batches/async_operations).
After each write, replace `TASK_UID` in `searchbloc_request tasks/TASK_UID`
with the returned `taskUid`. Continue only when the status is `succeeded`.

```bash
searchbloc_request indexes/products/settings --request PATCH --data '{
  "searchableAttributes": ["name", "brand", "description", "tags", "categories"],
  "filterableAttributes": ["brand", "categories", "colors", "sizes", "in_stock", "price", "rating", "created_at"],
  "sortableAttributes": ["price", "rating", "reviews", "created_at", "name"],
  "displayedAttributes": ["id", "name", "brand", "categories", "price", "rating", "reviews", "colors", "in_stock", "image_url", "thumb_url", "description"],
  "faceting": {"maxValuesPerFacet": 30}
}'
```

```bash
searchbloc_request indexes/products/documents --data-binary @assets/products_seed_500_clean.json
```

```bash
searchbloc_request indexes/products/search --data '{"q":"shoes","limit":3}'
unset key
unset -f searchbloc_request
```

Revoke the provisioning key after the import. Test the UI with the separate
search-only key, confirm anonymous index reads are denied and stop the
forward. Keep a single writer for this persistent database. Review a
verified backup and restore plan before changing the engine version.
