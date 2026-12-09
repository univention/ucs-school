<!--
SPDX-FileCopyrightText: 2025-2026 Univention GmbH
SPDX-License-Identifier: AGPL-3.0-only
-->

# UCS@school package update issue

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

See [README_Erratum.md](https://git.knut.univention.de/univention/dev/education/ucsschool/-/blob/5.2/doc/devel/README_Erratum.md) for details on each step.

- Pre-release preparation
  - [ ] Prepare a VM for testing
  - [ ] Verify you can do an errata release, not a full release
  - [ ] Verify Jenkins tests
  - [ ] Verify the advisories in `doc/errata/staging/` are correct and complete
- [ ] Trigger the errata release by pushing a `release-<version>-errataN` tag
  (uploads packages into the existing app version in the test App Center)
- [ ] Publish to the production App Center
  (trigger the `do_release` job;
  the announcement email and chat message are then sent automatically)
- [ ] Publish changelog and manual
- [ ] Review and merge the automatic "move advisories to published" merge request
- [ ] Close the released Bugzilla bugs
- [ ] QA the release

## Guidelines

How an issue is finished is defined in the [Definition of done](https://univention.gitpages.knut.univention.de/dev/internal/dev-handbook/dev-workflow/dod.html).
Always adhere to our [general review guidelines](https://univention.gitpages.knut.univention.de/dev/internal/dev-handbook/dev-workflow/review.html)
and the [UCS@school specific guidelines](https://univention.gitpages.knut.univention.de/dev/internal/dev-handbook/dev-workflow/review.html#qa-of-ucs-school-bugs).

/label ~"Team::ByteBenders"

/label ~Release

/status "Planned"
