# Contributing to UCS@school

:+1: :tada: Hello,
we are happy that you want to contribute to UCS@school! :tada: :+1:

Before you start,
read the following guidelines about contributing to the UCS@school packages.

## Report bugs and suggest improvements

Univention appreciates bug reports, improvement proposals, and pull requests.

You can create a bug report or an improvement suggestion
here in the [ucsschool repository](https://github.com/univention/ucs-school/issues).
Univention might then move the issue to the repository where it belongs.

Alternatively, create an issue in the GitHub repository of the respective component:

* [Apple School Manager Connector](https://github.com/univention/apple-school-manager/issues)
* [ID Connector](https://github.com/univention/ucsschool-id-connector/issues)
* [Kelvin REST API](https://github.com/univention/ucsschool-kelvin-rest-api/issues)
* [Kelvin REST API Python Client](https://github.com/univention/kelvin-rest-api-client/issues)
* [School Accounts Module](https://github.com/univention/school-accounts/issues)

## Pull requests

We appreciate every pull request
that improves the software or the documentation.

A pull request must meet the following requirements:

* Sign the [Contributor License Agreements](https://www.univention.com/about-us/open-source/contributor-agreement/).
  You can sign them either by sending us a fax,
  or digitally by filling out the form that you receive
  after you submit the pull request.

* Create an issue in a bug tracker (see [Report bugs and suggest improvements](#report-bugs-and-suggest-improvements)).
  Changes to the documentation don't need an issue.

* Either the issue or the pull request
  must describe the problem and the changes as exactly as possible.

* Write commit messages in the [Conventional Commits](https://www.conventionalcommits.org/) format.
  The `conventional-pre-commit` hook in `.pre-commit-config.yaml` checks the format.
  Name the issue in the message footer,
  as `Bug #12345` (Bugzilla) or `Issue univention/ucs-school#123` (GitHub).
  The following example shows a commit message for a GitHub issue:

  ```text
  fix(import): keep the school class when moving a user to another school

  Issue univention/ucs-school#123
  ```

* Make the changes in the current default branch.
  We release changes only for [maintained UCS versions](https://help.univention.com/t/maintenance-cycle-for-ucs/21843).

* Don't provide security fixes for issues that need to remain secret.
  Instead, submit a patch in a bug report in the
  [Bugzilla bug tracker](https://forge.univention.org/bugzilla/enter_bug.cgi)
  that has the `univentionstaff` flag enabled.
  Don't create GitHub issues for them, because GitHub issues are public.

## Code of conduct

Read the [Code of Conduct](./CODE_OF_CONDUCT.md).
It explains what we do before we approve a pull request,
and how you can influence how long that takes.

## Style guide

Format and style are checked by [pre-commit](https://pre-commit.com/) hooks.
Install and use them when creating pull requests.

Where no hook checks the style,
keep your code simple, clean, and readable.
