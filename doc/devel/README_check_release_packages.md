# Check release packages for readiness

<!--
SPDX-FileCopyrightText: 2023-2026 Univention GmbH

SPDX-License-Identifier: AGPL-3.0-only
-->

Before doing a release,
you need to ensure that you know exactly which packages need to be released,
and whether those packages are ready to be released.

Here is a quick overview of what you need to do:

- Verify whether the release can be an errata release or needs to be a full release.
- Verify Jenkins tests.
- Verify YAML advisories.

## Create a release ticket

Ideally, a release issue should already exist in GitLab,
blocked by all of the issues to be released.
However, if it doesn't exist,
create the issue and add all relevant GitLab issues.
Use this release issue for all steps in this section.

If you are doing a [full release](README_Releases.md),
you also need to create a Bugzilla bug and note the number on the release issue.

## Verify whether the release should be an errata release or a full release

Not every package should be released as a package update,
but instead needs to be released within a full [UCS@school App release](README_Releases.md).
Consider the [UCS rules](https://univention.gitpages.knut.univention.de/dev/internal/dev-handbook/guidelines/stability.html#errata-updates)
as a guideline to help you decide if a package can be released as an errata.
Basically, you should ensure an administrator doesn't need to take manual steps during the update.

For example, an errata release contains the following:

- No join script updates
- No backward-incompatible API changes

If you had planned to do an errata release but now realize you need to do a full release,
update the release issue and notify the team of the change of plans.

## Verify Jenkins tests

Check the following Jenkins jobs for any unusual failures that might be connected to the release:

- [Install U@S 5.0 Singleserver](https://jenkins2022.knut.univention.de/view/UCS@school/job/UCSschool-5.0/view/Daily%20Tests/job/Install%20Singleserver/)
- [Install U@S 5.0 Multiserver](https://jenkins2022.knut.univention.de/view/UCS@school/job/UCSschool-5.0/view/Daily%20Tests/job/Install%20Multiserver/)

## Verify GitLab issues, Bugzilla bugs, and YAML advisories

On the GitLab errata release issue,
there should be a list of issues blocking the errata release.
Every issue must be in a closed status.
If it isn't, it needs to be removed from the current release and put into the next release.

There is a [GitLab pipeline](https://git.knut.univention.de/univention/ucsschool/-/pipelines)
that you can run manually to verify Bugzilla and the YAML advisories.

1. Choose "Run pipeline".
2. Set the following variables:

   ```text
   pipeline: release
   release_bugs: 12345 12346  # Bugzilla bug numbers
   ```

3. The YAML advisories that were discovered and validated can be found in the `find-advisories` job.
   These need to be moved from the `staging` to the `published` folder.

### Manual verification

**NOTE: Ignore this section if you are able to run the pipeline.**

Sign in to [Bugzilla](https://forge.univention.org/bugzilla/index.cgi)
and do a comma-separated search for each of the bugs in the release
(for example, `55986,55751,50841`).
Check the following for each bug:

- The status must be "VERIFIED FIXED".
- It must have an assignee and a QA person listed.
- The target milestone must be set (for example, UCS@school 5.0 v4 errata).

For each bug in the errata release,
you need to verify the YAML advisories in the `ucsschool` repository.
Run the following commands in your local `ucsschool` repository:

```shell
git checkout main
git pull
cd ~/git/ucsschool/doc/errata/staging
```

First, make sure that all files are correctly labeled with the `*.yaml` extension
and fix anything that is `.yml`.
This ensures that scripts in these docs work as expected:

```shell
find . -name "*.yml" -exec bash -c 'mv "$0" "${0%.yml}.yaml"' {} \;
```

Commit the changes to Git.

To release a package, verify the following:

1. The advisory does not contain other bugs that are not part of the release.

   You can use [this script](../../.gitlab-ci/find-advisories)
   to automatically check which bugs are safe to release,
   and to find all advisory files you need to include in the release.
   Pass the bug numbers to the script:

   ```shell
   ./.gitlab-ci/find-advisories "12345 23456 34567"
   ```

   Make a note of the advisory files found for the release.
   You will need them later for
   [publishing packages to the Test App Center](README_manual_release.md#create-a-new-version-in-the-test-app-center-and-publish-new-packages)
   and when you move them to the `published` folder in preparation for
   [generating a changelog](../ucsschool-changelog/README.md).

2. The advisory is in the correct format.

   Use [this script](../../.gitlab-ci/validate-advisories) to check for mistakes.

   ```shell
   ./.gitlab-ci/validate-advisories "doc/errata/staging/ucs-school-lib.yaml ..."
   ```

3. In your editor of choice, do a manual inspection of each of the advisories:

   - Are the advisory messages for each bug in good English, easy to understand,
     and without spelling errors?
   - Is the advisory message in the right file
     (for example, sometimes we confuse `ucs-school-import` and `ucs-school-umc-import`)?
   - Compare the Debian changelog version and the advisory `fix` version.
   - Compare the advisory `fix` version with build details in the GitLab issue
     and/or the Bugzilla bug.

## One last check of what has changed

Ideally, the issues to be released will all be in the GitLab issue.
However, you might want to do a rough visual check of which packages have changed,
to verify that you don't have additional packages that might have been forgotten.

```shell
cd ~/git/ucsschool
# order files by last changed in git
git ls-files -z | xargs -0 ls -lt
```

This command can catch the following cases:

- Unreleased issues you didn't know about, which should be included in the release.
- Released issues that touched multiple packages
  but didn't update the changelog for all of them.

If you see any recent package changes that don't correspond to advisories,
you might need to ask about them in the `#ucsschool-dev` chat.
