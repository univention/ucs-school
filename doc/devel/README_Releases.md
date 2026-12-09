# Release instructions for a UCS@school app release

<!--
SPDX-FileCopyrightText: 2020-2026 Univention GmbH

SPDX-License-Identifier: AGPL-3.0-only
-->

There are two modes of release for UCS@school at the moment:
an application release
and a Debian package update for an _already published_ app version.
This document describes how to prepare and execute an application release for the UCS@school app.
For a Debian package update, see [README_Erratum.md](./README_Erratum.md).
A checklist is provided in the [release issue template](https://git.knut.univention.de/univention/dev/education/ucsschool/-/blob/5.2/.gitlab/issue_templates/release_issue.md).
Each item in that checklist corresponds to a subsection in this document.

## Pre-release preparation

### Prepare a VM for testing

If you don't have one already,
create a virtual machine (VM) with the [UCS@school images repository](https://git.knut.univention.de/univention/dev/internal/ucsschool-images).

### Check the minimum required UCS errata version

If needed for any package or feature,
the minimum required UCS errata version can be set
in the UCS@school App Center app configuration.

Keep in mind that the required errata level must not exceed
the latest patch level release of UCS.
This is because customers should be able to join secondary nodes
without updating them first.
For more information,
see [Release modalities of UCS@school](https://help.univention.com/t/release-modalities-of-ucs-school/21861).

## Verify Jenkins tests

Check the following Jenkins tests for errors related to the changes that are to be published.

- [Install Multiserver Test](https://jenkins2022.knut.univention.de/view/UCS@school/job/UCSschool-5.2/view/Daily%20Tests/job/Install%20Multiserver/)
- [Install Singleserver Test](https://jenkins2022.knut.univention.de/view/UCS@school/job/UCSschool-5.2/view/Daily%20Tests/job/Install%20Singleserver/)
- [Upgrade Multiserver Test](https://jenkins2022.knut.univention.de/view/UCS@school/job/UCSschool-5.2/job/Upgrade%20Multiserver/)
- [Upgrade Singleserver Test](https://jenkins2022.knut.univention.de/view/UCS@school/job/UCSschool-5.2/job/Upgrade%20Singleserver/)

## Tag an appropriate commit with the `release-<version>` tag

A tag of the form `release-<version>` will trigger a release pipeline.
The release pipeline will always contain a `doc-pipeline` in the `build` stage,
which can be used to publish the documentation for the specific `<version>`.
Additionally, the `release` stage contains a `do_release` job,
which, when triggered,
will publish the app with version `<version>`.

## Publish application with the `do_release` job in the tag pipeline

Click the `do_release` job in the tag pipeline.
This will publish the UCS@school app and, if successful,
will also send an email announcement and a Rocket.Chat message.

## Publish the manual with the `docs-merge-to-one-artifact` job

Clicking `docs-merge-to-one-artifact` will trigger the creation of a merge request in another repository,
https://git.knut.univention.de/univention/docs.univention.de,
which contains the documentation changes made in the UCS@school repository.
The merge request is set to merge automatically.
The only manual thing to do is,
for technical reasons,
to restart the `trigger search-index-update` job in the deploy stage on the merge pipeline.

## Update other public documentation

### Update or close Bugzilla bugs

Set all bugs published with this release to *CLOSED*.
You can get the bug numbers with this snippet:

```shell
today="$(date +%F)"  # e.g. 2026-03-05
grep -RhoP '^\s{2}\K\d+(?=:\s*$)' doc/errata/published/${today}-*.yaml | paste -sd, -
```

List the bugs in Bugzilla in the extended search by pasting the list in *Bugs numbered*.
Now click *Change Several Bugs at Once* underneath the columns.
This will enable you to select and modify the bugs you need.

Adjust and use this text as the comment for closing the mentioned bugs:

```text
UCS@school <version> has been released.

- https://docs.software-univention.de/ucsschool-changelog/<version>/en/changelog.html
- https://docs.software-univention.de/ucsschool-changelog/<version>/de/changelog.html

If this error occurs again, please clone this bug.
```

For new features, omit the last line.

### Create a new target milestone in Bugzilla

There are only some people with the permission to do so.
Ask one of the following persons to do it: Sönke, Florian, Arvid, Felix, or Nico.

### Update the maintenance information

See [release-dates](https://git.knut.univention.de/univention/dist/release-dates)
and the [ucsschool.yaml](https://git.knut.univention.de/univention/infrastructure/private/release-dates/-/blob/master/src/release_dates/products/ucsschool.yaml).
Adjust the previous release by adding the `date_maintenance` item.

### Update the overview pages

The [overview pages](https://git.knut.univention.de/univention/dev/docs/docs-overview-pages) need a tile for the changelog of a new app version.
After `check_release`,
the job `navigation-create-tile` of the release pipeline triggers that project,
which opens a merge request with the tile,
the intersphinx mappings in `conf.py`,
and the German translation.
The merge request is assigned to you and merges itself after its pipeline passes.
Errata releases don't trigger it,
because the changelog of the app version already has its tile.

The pipeline of that merge request fails
as long as the changelog isn't published on docs.software-univention.de,
because the navigation can't read the inventory of the changelog.
Retry the pipeline after the changelog has been published.

After the merge,
check that the links appear under the [UCS@school changelogs](https://docs.software-univention.de/release-notes_5.2.html.en).

### Add new document to search index

Update the `docsearch.config.json` in the [docsearch repository](https://git.knut.univention.de/univention/documentation/docsearch/) with the new changelog document.
If any other new document or document version was added with this release,
also add that document to the `docsearch.config.json`.

### Update the `latest` link

Finally, update [docs.univention.de](https://git.knut.univention.de/univention/docs.univention.de/-/blob/master/ucsschool-changelog/latest) to point to the latest version.

```shell
# in the repo root
cd ucsschool-changelog
rm latest
ln -s <version> latest
```

## QA the release

On the previously prepared VM,
update to the new UCS@school version and do a smoke test.

Follow the steps in [QA for a release](README_qa_for_release.md).
