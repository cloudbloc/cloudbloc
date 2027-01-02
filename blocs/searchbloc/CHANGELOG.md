# Changelog

## [1.2.0](https://github.com/cloudbloc/cloudbloc/compare/gcp-searchbloc-v1.1.0...gcp-searchbloc-v1.2.0) (2027-01-02)


### Features

* **searchbloc:** add private production profile and recoverable backups ([#108](https://github.com/cloudbloc/cloudbloc/issues/108)) ([88e81c9](https://github.com/cloudbloc/cloudbloc/commit/88e81c9472317d214bd9f422b23431a69566b166))

## [1.1.0](https://github.com/cloudbloc/cloudbloc/compare/gcp-searchbloc-v1.0.0...gcp-searchbloc-v1.1.0) (2027-01-02)


### Features

* **searchbloc:** add a standalone Kubernetes target and K3s example ([#98](https://github.com/cloudbloc/cloudbloc/issues/98)) ([50750a8](https://github.com/cloudbloc/cloudbloc/commit/50750a848ff6b9a891b6ce7ac2d7821b63732df0))

## [1.0.0](https://github.com/cloudbloc/cloudbloc/compare/gcp-searchbloc-v0.5.0...gcp-searchbloc-v1.0.0) (2026-12-30)


### ⚠ BREAKING CHANGES

* **kubernetes:** adopt v1 resources with guarded state migration ([#83](https://github.com/cloudbloc/cloudbloc/issues/83))

### Code Refactoring

* **kubernetes:** adopt v1 resources with guarded state migration ([#83](https://github.com/cloudbloc/cloudbloc/issues/83)) ([9b7ca54](https://github.com/cloudbloc/cloudbloc/commit/9b7ca546afce0b9d0a45e1ac67d01ddd5a4e716c))

## [0.5.0](https://github.com/cloudbloc/cloudbloc/compare/gcp-searchbloc-v0.4.4...gcp-searchbloc-v0.5.0) (2026-12-30)


### Features

* **appbloc,searchbloc:** integrate Cloud Armor policy support and reduce plan drift ([3060314](https://github.com/cloudbloc/cloudbloc/commit/306031409a465cbc9d1f0a0b1f317c4d3a2c995b))
* **appbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **catalog:** organize blocs by product and simplify Terraform dependencies ([#75](https://github.com/cloudbloc/cloudbloc/issues/75)) ([c875428](https://github.com/cloudbloc/cloudbloc/commit/c875428e06466c897fc9f661ae83f694bd0d863d))
* **cloudarmor:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **gke:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **obsbloc:** bootstrap initial release ([801a932](https://github.com/cloudbloc/cloudbloc/commit/801a93213e955798ea825fac89414d1cc9262b64))
* **obsbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **searchbloc:** add backup CronJob with GCS + Workload Identity ([996139b](https://github.com/cloudbloc/cloudbloc/commit/996139be37b55729e669561d0cf89ac98fcf13a7))
* **searchbloc:** add sample dataset and GCP demo with products index ([da7099d](https://github.com/cloudbloc/cloudbloc/commit/da7099d6fc82eddf4e3169a0645b29ae0fd9d5d9))
* **searchbloc:** add sample dataset for search ([a4dc09f](https://github.com/cloudbloc/cloudbloc/commit/a4dc09f5f840edcf6951c9bf4f8996b8636c54c2))
* **searchbloc:** add searchbloc bloc, and add searchbloc usage example ([6e36905](https://github.com/cloudbloc/cloudbloc/commit/6e36905eab29b46b78ba364c69d2ab5b13634fe0))
* **searchbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))


### Bug Fixes

* **homebloc:** trigger patch release ([#58](https://github.com/cloudbloc/cloudbloc/issues/58)) ([370c961](https://github.com/cloudbloc/cloudbloc/commit/370c9613c7e0c481f7380dae2a7444d9b73e26b3))
* **searchbloc:** bump to trigger patch release ([e57a553](https://github.com/cloudbloc/cloudbloc/commit/e57a553cfe3f29b987f0aa2873dfa8e8dff52145))
* **searchbloc:** correct pvc lifecycle ignore rules ([f5f34c5](https://github.com/cloudbloc/cloudbloc/commit/f5f34c582d44843122d6c7ac8a6f2077146254a9))
* **searchbloc:** correct pvc lifecycle ignore rules ([23fe6c4](https://github.com/cloudbloc/cloudbloc/commit/23fe6c4108b88ad35b787c593b3a6023ebe2daa0))
* **searchbloc:** trigger patch release ([1255344](https://github.com/cloudbloc/cloudbloc/commit/125534406b58633bc91369f8da626dfaefb06964))
* split main.tf into component files for all blocs ([dd8b918](https://github.com/cloudbloc/cloudbloc/commit/dd8b91825517d21c971c6fb25d24b1a226db41e3))

## [0.4.4](https://github.com/cloudbloc/cloudbloc/compare/gcp-searchbloc-v0.4.3...gcp-searchbloc-v0.4.4) (2026-06-26)


### Bug Fixes

* **homebloc:** trigger patch release ([#58](https://github.com/cloudbloc/cloudbloc/issues/58)) ([370c961](https://github.com/cloudbloc/cloudbloc/commit/370c9613c7e0c481f7380dae2a7444d9b73e26b3))

## [0.4.3](https://github.com/cloudbloc/cloudbloc/compare/gcp-searchbloc-v0.4.2...gcp-searchbloc-v0.4.3) (2025-12-10)


### Features

* This update introduces the feat: new GCP SiteBloc module and standardizes the Cloudbloc directory structure across modules, examples, and documentation. ([#31](https://github.com/cloudbloc/cloudbloc/issues/31)) ([d3ed058](https://github.com/cloudbloc/cloudbloc/commit/d3ed058c9c0b4b92ebd3e66d2317c9a9005d035f))


### Bug Fixes

* **searchbloc:** bump to trigger patch release ([e57a553](https://github.com/cloudbloc/cloudbloc/commit/e57a553cfe3f29b987f0aa2873dfa8e8dff52145))
* **searchbloc:** trigger patch release ([1255344](https://github.com/cloudbloc/cloudbloc/commit/125534406b58633bc91369f8da626dfaefb06964))

## [0.4.2](https://github.com/cloudbloc/cloudbloc/compare/searchbloc-0.4.1...searchbloc-0.4.2) (2025-09-18)


### Bug Fixes

* split main.tf into component files for all blocs ([dd8b918](https://github.com/cloudbloc/cloudbloc/commit/dd8b91825517d21c971c6fb25d24b1a226db41e3))

## [0.4.1](https://github.com/cloudbloc/cloudbloc/compare/searchbloc-0.4.0...searchbloc-0.4.1) (2025-09-18)


### Bug Fixes

* **searchbloc:** correct pvc lifecycle ignore rules ([f5f34c5](https://github.com/cloudbloc/cloudbloc/commit/f5f34c582d44843122d6c7ac8a6f2077146254a9))

## [0.4.0](https://github.com/cloudbloc/cloudbloc/compare/searchbloc-0.3.3...searchbloc-0.4.0) (2025-09-18)


### Features

* **appbloc,searchbloc:** integrate Cloud Armor policy support and reduce plan drift ([3060314](https://github.com/cloudbloc/cloudbloc/commit/306031409a465cbc9d1f0a0b1f317c4d3a2c995b))
* **appbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **cloudarmor:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **gke:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **obsbloc:** bootstrap initial release ([801a932](https://github.com/cloudbloc/cloudbloc/commit/801a93213e955798ea825fac89414d1cc9262b64))
* **obsbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **searchbloc:** add backup CronJob with GCS + Workload Identity ([996139b](https://github.com/cloudbloc/cloudbloc/commit/996139be37b55729e669561d0cf89ac98fcf13a7))
* **searchbloc:** add sample dataset and GCP demo with products index ([da7099d](https://github.com/cloudbloc/cloudbloc/commit/da7099d6fc82eddf4e3169a0645b29ae0fd9d5d9))
* **searchbloc:** add sample dataset for search ([a4dc09f](https://github.com/cloudbloc/cloudbloc/commit/a4dc09f5f840edcf6951c9bf4f8996b8636c54c2))
* **searchbloc:** add searchbloc bloc, and add searchbloc usage example ([6e36905](https://github.com/cloudbloc/cloudbloc/commit/6e36905eab29b46b78ba364c69d2ab5b13634fe0))
* **searchbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))


### Bug Fixes

* **searchbloc:** bump to trigger patch release ([e57a553](https://github.com/cloudbloc/cloudbloc/commit/e57a553cfe3f29b987f0aa2873dfa8e8dff52145))
* **searchbloc:** trigger patch release ([1255344](https://github.com/cloudbloc/cloudbloc/commit/125534406b58633bc91369f8da626dfaefb06964))

## [0.2.0](https://github.com/cloudbloc/cloudbloc/compare/searchbloc-0.1.0...searchbloc-0.2.0) (2025-09-11)


### Features

* **appbloc,searchbloc:** integrate Cloud Armor policy support and reduce plan drift ([3060314](https://github.com/cloudbloc/cloudbloc/commit/306031409a465cbc9d1f0a0b1f317c4d3a2c995b))
* **appbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **cloudarmor:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **gke:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **obsbloc:** bootstrap initial release ([801a932](https://github.com/cloudbloc/cloudbloc/commit/801a93213e955798ea825fac89414d1cc9262b64))
* **obsbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **searchbloc:** add sample dataset and GCP demo with products index ([da7099d](https://github.com/cloudbloc/cloudbloc/commit/da7099d6fc82eddf4e3169a0645b29ae0fd9d5d9))
* **searchbloc:** add sample dataset for search ([a4dc09f](https://github.com/cloudbloc/cloudbloc/commit/a4dc09f5f840edcf6951c9bf4f8996b8636c54c2))
* **searchbloc:** add searchbloc bloc, and add searchbloc usage example ([6e36905](https://github.com/cloudbloc/cloudbloc/commit/6e36905eab29b46b78ba364c69d2ab5b13634fe0))
* **searchbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
