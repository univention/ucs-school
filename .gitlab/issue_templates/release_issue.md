<!--
SPDX-FileCopyrightText: 2025-2026 Univention GmbH
SPDX-License-Identifier: AGPL-3.0-only
-->

# UCS@school release issue

| Product Value || Reasoning |
|-|-|-|
| User Impact | 0 | + covered by other issues  |
| Product Enablement | 0 | + only release |

## Accounting

- Univention GmbH (424)
- Development: Product Maintenance (14954)

kaze://localhost/14954?desc=UCS%40school+Release

## Context/description

UCS@school {{ version }} has to be released...

## Packages to be released

{{ packages }}

## Acceptance criteria

See [README_Releases.md](https://git.knut.univention.de/univention/dev/education/ucsschool/-/blob/5.2/doc/devel/README_Releases.md) for details on each step.

- [ ] Pre-release preparation
  - [ ] Check the minimum required UCS errata version
  - [ ] Prepare a VM for testing
  - [ ] Verify Jenkins tests
- [ ] Tag the commit that you want to release with the `release-<version>` tag
- [ ] Publish documentation with the `docs-merge-to-one-artifact` job
- [ ] Update other public information
  - [ ] Create a new target milestone in Bugzilla
  - [ ] Update the maintenance information in the `ucsschool.yaml` file
    in the [univention/dist/release-dates](https://git.knut.univention.de/univention/dist/release-dates) repository
    (for https://docs.software-univention.de/n/en/maintenance/ucsschool.html#maintenance-ucsschool)
    (run the [overview pages](https://git.knut.univention.de/univention/documentation/ucs-doc-overview-pages) pipeline to update the page)
  - [ ] Update the [overview pages](https://git.knut.univention.de/univention/documentation/ucs-doc-overview-pages)
  - [ ] Add the new changelog document to `docsearch.config.json`
    in the [docsearch repository](https://git.knut.univention.de/univention/documentation/docsearch/)
  - [ ] Update the `latest` link in [docs.univention.de](https://git.knut.univention.de/univention/docs.univention.de/-/blob/master/ucsschool-changelog/latest)
- [ ] Publish application with the `do_release` job in the tag pipeline
- [ ] Update or close Bugzilla bugs
- [ ] QA the release

## Guidelines

How an issue is finished is defined in the [Definition of done](https://univention.gitpages.knut.univention.de/dev/internal/dev-handbook/dev-workflow/dod.html).
Always adhere to our [general review guidelines](https://univention.gitpages.knut.univention.de/dev/internal/dev-handbook/dev-workflow/review.html)
and the [UCS@school specific guidelines](https://univention.gitpages.knut.univention.de/dev/internal/dev-handbook/dev-workflow/review.html#qa-of-ucs-school-bugs).

/label ~"Team::ByteBenders"

/label ~Release

/status "Planned"
