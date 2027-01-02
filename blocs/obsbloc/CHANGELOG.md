# Changelog

## [1.1.0](https://github.com/cloudbloc/cloudbloc/compare/gcp-obsbloc-v1.0.0...gcp-obsbloc-v1.1.0) (2027-01-02)


### Features

* **obsbloc:** support standalone Kubernetes monitoring and HTTP probes ([#100](https://github.com/cloudbloc/cloudbloc/issues/100)) ([46be4dd](https://github.com/cloudbloc/cloudbloc/commit/46be4dd97b1cd91256083c1d073e3bee285b91c8))

## [1.0.0](https://github.com/cloudbloc/cloudbloc/compare/gcp-obsbloc-v0.5.0...gcp-obsbloc-v1.0.0) (2026-12-30)


### ⚠ BREAKING CHANGES

* **kubernetes:** adopt v1 resources with guarded state migration ([#83](https://github.com/cloudbloc/cloudbloc/issues/83))

### Code Refactoring

* **kubernetes:** adopt v1 resources with guarded state migration ([#83](https://github.com/cloudbloc/cloudbloc/issues/83)) ([9b7ca54](https://github.com/cloudbloc/cloudbloc/commit/9b7ca546afce0b9d0a45e1ac67d01ddd5a4e716c))

## [0.5.0](https://github.com/cloudbloc/cloudbloc/compare/gcp-obsbloc-v0.4.4...gcp-obsbloc-v0.5.0) (2026-12-30)


### Features

* **appbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **catalog:** organize blocs by product and simplify Terraform dependencies ([#75](https://github.com/cloudbloc/cloudbloc/issues/75)) ([c875428](https://github.com/cloudbloc/cloudbloc/commit/c875428e06466c897fc9f661ae83f694bd0d863d))
* **cloudarmor:** add module for cloudarmor set up ([c5a908f](https://github.com/cloudbloc/cloudbloc/commit/c5a908fc9bd317e4c4fe08cd34f67f1582354884))
* **cloudarmor:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **edge:** add shared Cloud Armor module and wire into ObsBloc; suppress Autopilot drift with ignore\_changes ([eb049f0](https://github.com/cloudbloc/cloudbloc/commit/eb049f0c3dc3ad901262349ea2011f1f3036ceb9))
* **gke:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **obsbloc:** add obsbloc codebase ([ecdd740](https://github.com/cloudbloc/cloudbloc/commit/ecdd7409c23470818bcc9521ae7649ab09044c46))
* **obsbloc:** allow user-supplied Grafana dashboards (file-backed) + safe reload via checksum ([b0bbfc5](https://github.com/cloudbloc/cloudbloc/commit/b0bbfc5ca020013c4c7edf08cfc794fe4e758d4b))
* **obsbloc:** bootstrap initial release ([801a932](https://github.com/cloudbloc/cloudbloc/commit/801a93213e955798ea825fac89414d1cc9262b64))
* **obsbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **searchbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))


### Bug Fixes

* **homebloc:** trigger patch release ([#58](https://github.com/cloudbloc/cloudbloc/issues/58)) ([370c961](https://github.com/cloudbloc/cloudbloc/commit/370c9613c7e0c481f7380dae2a7444d9b73e26b3))
* **searchbloc:** bump to trigger patch release ([e57a553](https://github.com/cloudbloc/cloudbloc/commit/e57a553cfe3f29b987f0aa2873dfa8e8dff52145))
* **searchbloc:** trigger patch release ([1255344](https://github.com/cloudbloc/cloudbloc/commit/125534406b58633bc91369f8da626dfaefb06964))
* split main.tf into component files for all blocs ([dd8b918](https://github.com/cloudbloc/cloudbloc/commit/dd8b91825517d21c971c6fb25d24b1a226db41e3))

## [0.4.4](https://github.com/cloudbloc/cloudbloc/compare/gcp-obsbloc-v0.4.3...gcp-obsbloc-v0.4.4) (2026-06-26)


### Bug Fixes

* **homebloc:** trigger patch release ([#58](https://github.com/cloudbloc/cloudbloc/issues/58)) ([370c961](https://github.com/cloudbloc/cloudbloc/commit/370c9613c7e0c481f7380dae2a7444d9b73e26b3))

## [0.4.3](https://github.com/cloudbloc/cloudbloc/compare/gcp-obsbloc-v0.4.2...gcp-obsbloc-v0.4.3) (2025-12-10)


### Features

* This update introduces the feat: new GCP SiteBloc module and standardizes the Cloudbloc directory structure across modules, examples, and documentation. ([#31](https://github.com/cloudbloc/cloudbloc/issues/31)) ([d3ed058](https://github.com/cloudbloc/cloudbloc/commit/d3ed058c9c0b4b92ebd3e66d2317c9a9005d035f))


### Bug Fixes

* **searchbloc:** bump to trigger patch release ([e57a553](https://github.com/cloudbloc/cloudbloc/commit/e57a553cfe3f29b987f0aa2873dfa8e8dff52145))
* **searchbloc:** trigger patch release ([1255344](https://github.com/cloudbloc/cloudbloc/commit/125534406b58633bc91369f8da626dfaefb06964))

## [0.4.2](https://github.com/cloudbloc/cloudbloc/compare/obsbloc-0.4.1...obsbloc-0.4.2) (2025-09-18)


### Bug Fixes

* split main.tf into component files for all blocs ([dd8b918](https://github.com/cloudbloc/cloudbloc/commit/dd8b91825517d21c971c6fb25d24b1a226db41e3))

## [0.4.1](https://github.com/cloudbloc/cloudbloc/compare/obsbloc-0.4.0...obsbloc-0.4.1) (2025-09-18)


### Bug Fixes

* **searchbloc:** bump to trigger patch release ([e57a553](https://github.com/cloudbloc/cloudbloc/commit/e57a553cfe3f29b987f0aa2873dfa8e8dff52145))
* **searchbloc:** trigger patch release ([1255344](https://github.com/cloudbloc/cloudbloc/commit/125534406b58633bc91369f8da626dfaefb06964))

## [0.4.0](https://github.com/cloudbloc/cloudbloc/compare/obsbloc-0.3.0...obsbloc-0.4.0) (2025-09-12)


### Features

* **appbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **cloudarmor:** add module for cloudarmor set up ([c5a908f](https://github.com/cloudbloc/cloudbloc/commit/c5a908fc9bd317e4c4fe08cd34f67f1582354884))
* **cloudarmor:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **edge:** add shared Cloud Armor module and wire into ObsBloc; suppress Autopilot drift with ignore\_changes ([eb049f0](https://github.com/cloudbloc/cloudbloc/commit/eb049f0c3dc3ad901262349ea2011f1f3036ceb9))
* **gke:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **obsbloc:** add obsbloc codebase ([ecdd740](https://github.com/cloudbloc/cloudbloc/commit/ecdd7409c23470818bcc9521ae7649ab09044c46))
* **obsbloc:** allow user-supplied Grafana dashboards (file-backed) + safe reload via checksum ([b0bbfc5](https://github.com/cloudbloc/cloudbloc/commit/b0bbfc5ca020013c4c7edf08cfc794fe4e758d4b))
* **obsbloc:** bootstrap initial release ([801a932](https://github.com/cloudbloc/cloudbloc/commit/801a93213e955798ea825fac89414d1cc9262b64))
* **obsbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **searchbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))

## [0.2.0](https://github.com/cloudbloc/cloudbloc/compare/obsbloc-0.1.0...obsbloc-0.2.0) (2025-09-11)


### Features

* **appbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **cloudarmor:** add module for cloudarmor set up ([c5a908f](https://github.com/cloudbloc/cloudbloc/commit/c5a908fc9bd317e4c4fe08cd34f67f1582354884))
* **cloudarmor:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **edge:** add shared Cloud Armor module and wire into ObsBloc; suppress Autopilot drift with ignore\_changes ([eb049f0](https://github.com/cloudbloc/cloudbloc/commit/eb049f0c3dc3ad901262349ea2011f1f3036ceb9))
* **gke:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **obsbloc:** add obsbloc codebase ([ecdd740](https://github.com/cloudbloc/cloudbloc/commit/ecdd7409c23470818bcc9521ae7649ab09044c46))
* **obsbloc:** allow user-supplied Grafana dashboards (file-backed) + safe reload via checksum ([b0bbfc5](https://github.com/cloudbloc/cloudbloc/commit/b0bbfc5ca020013c4c7edf08cfc794fe4e758d4b))
* **obsbloc:** bootstrap initial release ([801a932](https://github.com/cloudbloc/cloudbloc/commit/801a93213e955798ea825fac89414d1cc9262b64))
* **obsbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **searchbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
