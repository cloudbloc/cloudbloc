# Changelog

## [1.0.0](https://github.com/cloudbloc/cloudbloc/compare/gcp-appbloc-v0.5.0...gcp-appbloc-v1.0.0) (2026-12-30)


### ⚠ BREAKING CHANGES

* **kubernetes:** adopt v1 resources with guarded state migration ([#83](https://github.com/cloudbloc/cloudbloc/issues/83))

### Code Refactoring

* **kubernetes:** adopt v1 resources with guarded state migration ([#83](https://github.com/cloudbloc/cloudbloc/issues/83)) ([9b7ca54](https://github.com/cloudbloc/cloudbloc/commit/9b7ca546afce0b9d0a45e1ac67d01ddd5a4e716c))

## [0.5.0](https://github.com/cloudbloc/cloudbloc/compare/gcp-appbloc-v0.4.4...gcp-appbloc-v0.5.0) (2026-12-30)


### Features

* **catalog:** organize blocs by product and simplify Terraform dependencies ([#75](https://github.com/cloudbloc/cloudbloc/issues/75)) ([c875428](https://github.com/cloudbloc/cloudbloc/commit/c875428e06466c897fc9f661ae83f694bd0d863d))


### Bug Fixes

* **homebloc:** trigger patch release ([#58](https://github.com/cloudbloc/cloudbloc/issues/58)) ([370c961](https://github.com/cloudbloc/cloudbloc/commit/370c9613c7e0c481f7380dae2a7444d9b73e26b3))
* **searchbloc:** bump to trigger patch release ([e57a553](https://github.com/cloudbloc/cloudbloc/commit/e57a553cfe3f29b987f0aa2873dfa8e8dff52145))
* **searchbloc:** trigger patch release ([1255344](https://github.com/cloudbloc/cloudbloc/commit/125534406b58633bc91369f8da626dfaefb06964))

## [0.4.4](https://github.com/cloudbloc/cloudbloc/compare/gcp-appbloc-v0.4.3...gcp-appbloc-v0.4.4) (2026-06-26)


### Bug Fixes

* **homebloc:** trigger patch release ([#58](https://github.com/cloudbloc/cloudbloc/issues/58)) ([370c961](https://github.com/cloudbloc/cloudbloc/commit/370c9613c7e0c481f7380dae2a7444d9b73e26b3))

## [0.4.3](https://github.com/cloudbloc/cloudbloc/compare/gcp-appbloc-v0.4.2...gcp-appbloc-v0.4.3) (2025-12-10)


### Features

* This update introduces the feat: new GCP SiteBloc module and standardizes the Cloudbloc directory structure across modules, examples, and documentation. ([#31](https://github.com/cloudbloc/cloudbloc/issues/31)) ([d3ed058](https://github.com/cloudbloc/cloudbloc/commit/d3ed058c9c0b4b92ebd3e66d2317c9a9005d035f))


### Bug Fixes

* **searchbloc:** bump to trigger patch release ([e57a553](https://github.com/cloudbloc/cloudbloc/commit/e57a553cfe3f29b987f0aa2873dfa8e8dff52145))
* **searchbloc:** trigger patch release ([1255344](https://github.com/cloudbloc/cloudbloc/commit/125534406b58633bc91369f8da626dfaefb06964))

## [0.4.2](https://github.com/cloudbloc/cloudbloc/compare/appbloc-0.4.1...appbloc-0.4.2) (2025-09-18)


### Bug Fixes

* split main.tf into component files for all blocs ([dd8b918](https://github.com/cloudbloc/cloudbloc/commit/dd8b91825517d21c971c6fb25d24b1a226db41e3))

## [0.4.1](https://github.com/cloudbloc/cloudbloc/compare/appbloc-0.4.0...appbloc-0.4.1) (2025-09-18)


### Bug Fixes

* **searchbloc:** bump to trigger patch release ([e57a553](https://github.com/cloudbloc/cloudbloc/commit/e57a553cfe3f29b987f0aa2873dfa8e8dff52145))
* **searchbloc:** trigger patch release ([1255344](https://github.com/cloudbloc/cloudbloc/commit/125534406b58633bc91369f8da626dfaefb06964))

## [0.4.0](https://github.com/cloudbloc/cloudbloc/compare/appbloc-0.3.0...appbloc-0.4.0) (2025-09-12)


### Features

* **appbloc,searchbloc:** integrate Cloud Armor policy support and reduce plan drift ([3060314](https://github.com/cloudbloc/cloudbloc/commit/306031409a465cbc9d1f0a0b1f317c4d3a2c995b))
* **appbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **cloudarmor:** add cloudarmor for appsbloc ([3b45a40](https://github.com/cloudbloc/cloudbloc/commit/3b45a4083614a64e7b12bd31dcddd17b2863fc85))
* **cloudarmor:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **gke:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **obsbloc:** bootstrap initial release ([801a932](https://github.com/cloudbloc/cloudbloc/commit/801a93213e955798ea825fac89414d1cc9262b64))
* **obsbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **searchbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))

## [0.2.0](https://github.com/cloudbloc/cloudbloc/compare/appbloc-0.1.0...appbloc-0.2.0) (2025-09-11)


### Features

* **appbloc,searchbloc:** integrate Cloud Armor policy support and reduce plan drift ([3060314](https://github.com/cloudbloc/cloudbloc/commit/306031409a465cbc9d1f0a0b1f317c4d3a2c995b))
* **appbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **cloudarmor:** add cloudarmor for appsbloc ([3b45a40](https://github.com/cloudbloc/cloudbloc/commit/3b45a4083614a64e7b12bd31dcddd17b2863fc85))
* **cloudarmor:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **gke:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **obsbloc:** bootstrap initial release ([801a932](https://github.com/cloudbloc/cloudbloc/commit/801a93213e955798ea825fac89414d1cc9262b64))
* **obsbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
* **searchbloc:** bootstrap initial release ([c3f8666](https://github.com/cloudbloc/cloudbloc/commit/c3f8666d2fc38c3f3924a89e20a78b69c7e3cb80))
