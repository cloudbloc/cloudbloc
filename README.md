[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](.github/CONTRIBUTING.md)
[![release-please](https://img.shields.io/badge/release--please-monorepo-success)](https://github.com/googleapis/release-please)


# Cloudbloc — Cloud Building Blocks

[Choose a Terraform module](blocs/) · [Try a mock deployment](examples/#try-a-mock-plan) · [Optional CLI](cli/)

Use a bloc directly in your existing Terraform project. The CLI adds offline previews,
rendering and upgrade review for selected targets.

## ⚡ SaaS-as-Code
**One Terraform module (bloc) = One SaaS replacement.**

👉 **SaaS-as-Code**: opinionated Terraform + Kubernetes modules that let you replace overpriced SaaS with **self-hosted building blocks on your Cloud.**

💡 With Cloudbloc, you don’t stitch together infra. You drop in **one module** and get a **core SaaS replacement** running in your cluster.
Just set a few variables → production-ready stack. No YAML sprawl. No manual plumbing.

> 🔓 **Everything in this repository is open source and will remain free forever.**

---

## 🌐 Live Demos

| Bloc          | Live URL                                              | Replacement        |
|---------------|-------------------------------------------------------|--------------------|
| 🚀 **AppBloc**   | [cloudbloc.io](https://cloudbloc.io)                     | Heroku Core             |
| 📊 **ObsBloc**   | [obsbloc.cloudbloc.io](https://obsbloc.cloudbloc.io)     | Datadog Core            |
| 🔍 **SearchBloc**| [searchbloc.cloudbloc.io](https://searchbloc.cloudbloc.io) | Application search with Meilisearch |

---
### 📸 Screenshots

**🚀 AppBloc**
<img src="./screenshots/appbloc_demo.png" alt="AppBloc Demo" width="800"/>

**📊 ObsBloc**
<img src="./screenshots/obsbloc_demo.png" alt="ObsBloc Demo" width="800"/>

**🔍 SearchBloc**
<img src="./screenshots/searchbloc_demo.png" alt="SearchBloc Demo" width="800"/>

---

**Cloudbloc** is the next step after *IaaS, IaC, and SaaS.*

🔧 **How it works:**
Each bloc is a pre-packaged Terraform module that wires up the right cloud + Kubernetes resources for you. **Minimal infra work, maximum leverage.**

> 🔓 **Everything in this repository is open source and will remain free forever.**

---

### 💸 Why it matters

Most teams burn **\$50K–\$500K per year** on SaaS, and actually use **10–20% of the features.**
With today’s OSS ecosystem, you can cover the critical pieces for **10% of the cost** — if you have the right building blocks.

**Cloudbloc delivers those blocks.**
Deploy production-ready modules straight into your GCP cluster:

* **No YAML wrangling**
* **No SaaS lock-in**
* **No million-dollar bills**

---

### 🚀 Current status

> **MVP / Alpha** — These blocs are already running on real **GKE** clusters.
> Expect sharp edges, but development is moving fast. Open issues/PRs and I’ll respond quickly.
> Currently built for **GCP**, with plans to expand to **AWS** as the next step.

---

### 🧱 What is Cloudbloc?

Cloudbloc is a suite of **Terraform + Kubernetes modules** (“blocs”) that give you clean, opinionated, self-hosted replacements for common SaaS.

* **Ship quickly** with sane defaults
* **Customize infinitely** to fit your stack
* **Deploy an entire SaaS with a single bloc** — one Terraform module, end-to-end

This is **infra for platform teams** who want control, speed, and massive SaaS cost savings.

---

## Choose a bloc

Browse the [product catalog](blocs/) for supported targets and examples. Each
implementation lives under `blocs/<product>/terraform/<target>`. [Foundations](foundations/)
provision shared infrastructure. [Runtime boundaries](docs/runtimes/) describe which settings travel with an app.

Start with the [Appbloc local-to-cloud exercise](examples/appbloc/). It checks the
same workload against Kubernetes and GKE with mock providers, without creating cloud resources.
For an existing deployment, follow the [migration guide](docs/catalog-migration.md).

## Security / tfvars
- Sensitive tfvars are excluded by .gitignore. Use -var-file to pass secrets or keep per-environment tfvars outside version control.

---

## 🌟 Why Cloudbloc

* **Own your stack**: run core infra in your cloud, not someone else’s
* **Sane defaults**: Autopilot-aware equality rules and resource hints keep plans quiet
* **GitOps-friendly**: labels/annotations and predictable names

---

## 📈 Evolution of Infrastructure Delivery

```mermaid
timeline
    title Evolution of Infrastructure Delivery
    2006 : IaaS — Infrastructure on demand (AWS EC2, GCP Compute Engine)
    2012 : IaC — Declarative infra as code (Terraform, CloudFormation)
    2010s : SaaS — Fully managed apps (Datadog, Dropbox, Snowflake)
    2020s+ : SaC — SaaS-as-Code (Cloudbloc: ObsBloc, SearchBloc, AppBloc)
```

---

## 🏗 Architecture snapshots

**AppBloc (edge)**

```
User ⇄ HTTPS ⇄ Google LB ⇄ Ingress ⇄ Service ⇄ Pod(s)
            └─ ManagedCertificate + (optional) Cloud Armor
```

**ObsBloc (high-level)**

```
┌──────────────┐     scrape     ┌─────────────┐
│   Grafana    │ ◀────────────▶ │ Prometheus │
└──────┬───────┘                └─────┬──────┘
       │  ingress/port                │ scrape targets
```

**SearchBloc**

```
┌─────────────┐   /api/*    ┌──────────────┐
│   Nginx     │ ─────────▶  │ Meilisearch  │
│  (static UI)│    7700     │   :7700      │
└────┬────────┘             └────┬─────────┘
     │  / (UI)                       │ PVC (/data)
     ▼                               ▼
  ConfigMap (UI)              PersistentVolumeClaim

           ┌───────────────────────────┐
           │ CronJob → GCS (backups)  │
           └───────────────────────────┘
```

---

## 🗺 Status & Roadmap

**Status:** MVP/Alpha on real GKE clusters. Built for GCP; AWS next.

**Next milestones:**

* Searchbloc uses Meilisearch. Verify the [private profile](blocs/searchbloc/terraform/kubernetes/production/) with a real backup and recovery drill.
* Later, evaluate OpenSearch for workloads that require distributed search and analytics. Keep Meilisearch as the default.
* ObsBloc: default dashboards bundle + import script; optional auth for Grafana admin
* AppBloc: more redirect/host-rule examples; docs for Cloud Armor policies
* Multi-cloud: extend beyond GCP to AWS
* CI: `terraform fmt`/`validate`, `tflint` on touched paths

---

## 🔖 Versioning & releases

* Conventional Commits per bloc scope, e.g. `feat(searchbloc): ...`, `fix(obsbloc): ...`
* Monorepo **release-please (manifest)** creates tags like `searchbloc-0.4.2`
* Consumers should pin to a tag in the module source `?ref=…`

To trigger a patch release of one bloc without code changes:

```bash
git commit --allow-empty -m "fix(searchbloc): trigger patch release"
git push
```

---

## 🤝 Contributing

* Keep changes scoped under a bloc folder (e.g. `blocs/searchbloc/…`)
* Run `terraform fmt` and `terraform validate` before opening a PR
* Update bloc READMEs when inputs/outputs change

**Issue template:** include module version, Terraform version, providers, and a minimal repro.

---

## 🔒 Security & Ops notes

* Never commit secrets. Pass `meili_master_key` via TF vars or a secret manager
* Prefer TLS for public endpoints and limit ingress with Cloud Armor where applicable
* Autopilot users: equality rules are tuned to avoid noisy plan diffs; open an issue if you see churn
* Production: use Cloud Armor or equivalent WAF for public endpoints (examples included).

---

## 📜 License

Apache-2.0 (see LICENSE in repo root).
Everything in this repository is open source and will remain free forever.

---

🚀 Try it out, open issues, or suggest a bloc you’d like to see next.
