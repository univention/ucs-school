#!/usr/share/ucs-test/runner /usr/bin/pytest-3 -l -v -s
## -*- coding: utf-8 -*-
## desc: the shortcuts mode maps the class share and follows a renamed class
## roles: [domaincontroller_master, domaincontroller_slave]
## tags: [apptest, ucsschool, ucsschool_base1, ucs-school-netlogon-user-logonscripts]
## exposure: dangerous
## packages: [ucs-school-netlogon-user-logonscripts]

import os
import subprocess
import time
from collections.abc import Iterator

import pytest

import univention.testing.ucr as ucr_test
from ucsschool.lib.models.group import SchoolClass
from ucsschool.netlogon import get_netlogon_path_list
from univention.config_registry import ConfigRegistry


def restart_daemon() -> None:
    subprocess.check_call(["systemctl", "restart", "ucs-school-netlogon-user-logonscripts"])


@pytest.fixture
def shortcuts_mode() -> Iterator[ConfigRegistry]:
    with ucr_test.UCSTestConfigRegistry() as ucr:
        ucr.handler_set(["ucsschool/userlogon/windows/mode=shortcuts"])
        restart_daemon()
        yield ucr
    restart_daemon()


def wait_for_class_share(ucr: ConfigRegistry, user_dir: str, class_name: str, timeout: int = 120) -> str:
    drive = "{}: \\\\{}\\{}".format(
        ucr.get("ucsschool/userlogon/classshareletter", "K").replace(":", "").strip(),
        ucr["hostname"],
        class_name,
    )
    link = os.path.join(
        user_dir, ucr.get("ucsschool/userlogon/shares_foldername", "Eigene Shares"), class_name + ".URL"
    )
    for _ in range(timeout):
        try:
            with open(os.path.join(user_dir, "drives.txt")) as fp:
                if drive in fp.read().splitlines() and os.path.exists(link):
                    return link
        except IOError:
            pass
        time.sleep(1)
    pytest.fail("no {!r} and {!r} for {!r} after {}s".format(drive, link, user_dir, timeout))


def test_class_share_follows_renamed_class(schoolenv, shortcuts_mode: ConfigRegistry) -> None:
    ucr = shortcuts_mode
    ou_name, _ = schoolenv.create_ou(name_edudc=ucr["hostname"])
    class_name, class_dn = schoolenv.create_school_class(ou_name)
    username, _ = schoolenv.create_user(ou_name, classes=class_name)
    user_dir = os.path.join(get_netlogon_path_list()[0], username)
    old_link = wait_for_class_share(ucr, user_dir, class_name)

    school_class = SchoolClass.from_dn(class_dn, ou_name, schoolenv.lo)
    new_name = school_class.name = class_name + "x"
    school_class.modify(schoolenv.lo)

    wait_for_class_share(ucr, user_dir, new_name)
    assert not os.path.exists(old_link)
