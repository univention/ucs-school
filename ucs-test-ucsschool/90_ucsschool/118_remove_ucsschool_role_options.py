#!/usr/share/ucs-test/runner pytest-3 -s -l -v
## -*- coding: utf-8 -*-
## desc: Removing UCS@school role options keeps ucsschoolType exactly while a role option is left
## tags: [apptest,ucsschool,ucsschool_base1]
## roles: [domaincontroller_master]
## exposure: careful
## packages:
##   - ucs-school-import
## bugs: [60243]

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from univention.testing import utils

if TYPE_CHECKING:
    from univention.testing.udm import UCSTestUDM

ROLE_OPTIONS = [
    "ucsschoolAdministrator",
    "ucsschoolLegalGuardian",
    "ucsschoolStaff",
    "ucsschoolStudent",
    "ucsschoolTeacher",
]


@pytest.mark.parametrize("option", ROLE_OPTIONS)
def test_remove_last_ucsschool_role_option(udm_session: UCSTestUDM, option: str) -> None:
    dn, _ = udm_session.create_user(options=["default", option], ucsschoolRole=["dummy:school:dummy"])
    lo = utils.get_ldap_connection()
    assert {b"ucsschoolType", option.encode()} <= set(lo.getAttr(dn, "objectClass"))

    udm_session.modify_object("users/user", dn=dn, options=["default"])

    attrs = lo.get(dn)
    assert not {b"ucsschoolType", option.encode()} & set(attrs["objectClass"])
    assert "ucsschoolRole" not in attrs


def test_remove_one_of_two_ucsschool_role_options(udm_session: UCSTestUDM) -> None:
    dn, _ = udm_session.create_user(
        options=["default", "ucsschoolTeacher", "ucsschoolAdministrator"],
        ucsschoolRole=["teacher:school:dummy"],
    )

    udm_session.modify_object("users/user", dn=dn, options=["default", "ucsschoolTeacher"])

    attrs = utils.get_ldap_connection().get(dn)
    assert {b"ucsschoolType", b"ucsschoolTeacher"} <= set(attrs["objectClass"])
    assert b"ucsschoolAdministrator" not in attrs["objectClass"]
    assert attrs["ucsschoolRole"] == [b"teacher:school:dummy"]
