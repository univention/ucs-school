# Contributing to Univention

:+1: :tada: Hello,
we are happy that you want to contribute to UCS@school! :tada: :+1:

Before you start,
read the following guidelines about contributing to the UCS@school packages.

## Pull requests

We appreciate every pull request
that improves the software or the documentation.

A pull request must meet the following requirements:

* Sign the [Contributor License Agreements](https://www.univention.com/about-us/open-source/contributor-agreement/).
  You can sign them either by sending us a fax,
  or digitally by filling out the form that you receive
  after you submit the pull request.

* Create an issue in the [Bugzilla bug tracker](https://forge.univention.org/bugzilla/enter_bug.cgi).
  Changes in the documentation don't necessarily need an issue.

* Either the bug report or the pull request
  must describe the problem and the changes as exactly as possible.

* All commit messages must contain the bug number in the format `Bug #12345`.

* Make the changes in the current default branch.
  We release changes only for [maintained UCS versions](https://help.univention.com/t/maintenance-cycle-for-ucs/21843).

* Don't provide security fixes for issues that need to remain secret.
  Instead, submit a patch in a bug report in the
  [Bugzilla bug tracker](https://forge.univention.org/bugzilla/enter_bug.cgi)
  that has the `univentionstaff` flag enabled.

## Code of conduct

We can't approve every pull request immediately.
Before a patch can go into Univention products,
we have to do the following tasks:

* **Check for side effects**:
  Changes might introduce regressions
  or break behavior for other existing customers.
* **Adjust the documentation**.
* **Consider security or usability aspects**.
* **Prioritize against other tasks**:
  We work on many topics, and sometimes other things are more urgent.
* **Plan the release**: We need to decide which UCS release fits best.

You can influence how long this takes:

* **Be open and friendly**.
* **Be patient**.
* **Be agreeable**: Sometimes we have a different opinion.
* **Use English**: Our preferred language is English.
  English makes it easier for all contributors to understand each other.
* **Provide relevant details**:
  Describe your environment, the problem, how to reproduce it,
  and how you solved it.
* **Think about other users**:
  Is the feature helpful for many users, or is the change customer specific?
  Might there be a better solution that uses or provides an API?
* **Follow the [style guide](#style-guide)**.

## Style guide

For Python code, we use the [Black formatter](https://github.com/psf/black).

We don't have style conventions for other programming languages,
but we advise you to keep your code simple, clean, and readable.
