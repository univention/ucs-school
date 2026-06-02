#!/usr/bin/pytest-3
# -*- coding: utf-8 -*-
#
# SPDX-FileCopyrightText: 2020-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

import importlib.util
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, List, NamedTuple, Optional  # noqa: F401

import pytest

if sys.version_info.major > 2:  # noqa: UP036
    import builtins
    from unittest import mock

    orig_import = builtins.__import__
    mock_import_func = "builtins.__import__"
else:
    import mock

    orig_import = __import__
    mock_import_func = "__builtin__.__import__"

if TYPE_CHECKING:
    import logging  # noqa: F401

    from typing_extensions import Protocol

    from univention.config_registry import ConfigRegistry  # noqa: F401
    from univention.lib.package_manager import PackageManager  # noqa: F401

    StdoutStderr = NamedTuple("StdoutStderr", [("stdout", str), ("stderr", "str")])

    class JoinHookModule(Protocol):
        log = None  # type: Optional[logging.Logger]
        ucr = None  # type: Optional[ConfigRegistry]
        StdoutStderr = None  # type: StdoutStderr

        @staticmethod
        def call_cmd_locally(*cmd):  # type: (*str) -> StdoutStderr
            pass

        @staticmethod
        def determine_app_version(primary_node_app_version, package_manager):
            # type: (str, PackageManager) -> str
            pass

        @staticmethod
        def install_veyon_app(options, roles_pkg_list):  # type: (Any, List[str]) -> None
            pass


JOIN_HOOK_FILE = "ucsschool-join-hook.py"


class MockPackage(object):
    _version = 0

    @property
    def installed(self):
        return self

    @property
    def version(self):
        return self._version

    @version.setter
    def version(self, value):
        self._version = value


options_mock = mock.MagicMock()
package = MockPackage()
package_manager = mock.MagicMock()
package_manager.get_package.return_value = package
ucr_mock = mock.MagicMock()


def import_mock(name, *args):
    if name in [
        "ldap.filter",
        "univention.admin",
        "univention.config_registry",
        "univention.lib.package_manager",
    ]:
        return mock.MagicMock()
    return orig_import(name, *args)


@pytest.fixture(scope="session")
def join_hook_module():
    module_name = JOIN_HOOK_FILE[:-3]
    module_path = Path(__file__).resolve().parent.parent / JOIN_HOOK_FILE

    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module {module_name!r} from {module_path}")

    module = importlib.util.module_from_spec(spec)

    with mock.patch(mock_import_func, side_effect=import_mock):
        spec.loader.exec_module(module)

    return module


def role_id(roles):  # type: (List[str]) -> str
    return roles[0] if roles else "<empty list>"


def test_determine_app_version_lower_than_req_for_44v7(join_hook_module):
    # type: (JoinHookModule) -> None
    primary_node_app_version = "4.4 v7"
    for local_errata_version in ("3.1.2-999", "4.4.5-999", "4.4.6-761"):
        package.version = local_errata_version
        with mock.patch.object(join_hook_module, "log") as log_mock:
            result_version = join_hook_module.determine_app_version(
                primary_node_app_version, package_manager
            )
            assert result_version == "4.4 v6"
            assert log_mock.warning.called


def test_determine_app_version_equals_req_for_44v7(join_hook_module):
    # type: (JoinHookModule) -> None
    primary_node_app_version = "4.4 v7"
    package.version = "4.4.6-762"
    with mock.patch.object(join_hook_module, "log") as log_mock:
        result_version = join_hook_module.determine_app_version(
            primary_node_app_version, package_manager
        )
        assert result_version == "4.4 v7"
        assert not log_mock.warning.called


def test_determine_app_version_higher_than_req_for_44v7(join_hook_module):
    # type: (JoinHookModule) -> None
    primary_node_app_version = "4.4 v7"
    for local_errata_version in ("4.4.6-763", "4.4.6-999", "4.5.0-0", "4.5", "4.6.0-0", "5.0.0-0"):
        package.version = local_errata_version
        with mock.patch.object(join_hook_module, "log") as log_mock:
            result_version = join_hook_module.determine_app_version(
                primary_node_app_version, package_manager
            )
            assert result_version == "4.4 v7"
            assert not log_mock.warning.called


def test_determine_app_version_lower_than_req_for_44v9(join_hook_module):
    # type: (JoinHookModule) -> None
    primary_node_app_version = "4.4 v9"
    for local_errata_version, expected in (
        ("3.1.2-999", "4.4 v6"),
        ("4.4.6-761", "4.4 v6"),
        ("4.4.6-999", "4.4 v8"),
        ("4.4.7-840", "4.4 v8"),
    ):
        package.version = local_errata_version
        with mock.patch.object(join_hook_module, "log") as log_mock:
            result_version = join_hook_module.determine_app_version(
                primary_node_app_version, package_manager
            )
            assert result_version == expected
            assert log_mock.warning.called


def test_determine_app_version_equals_req_for_44v9(join_hook_module):
    # type: (JoinHookModule) -> None
    primary_node_app_version = "4.4 v9"
    package.version = "4.4.7-841"
    with mock.patch.object(join_hook_module, "log") as log_mock:
        result_version = join_hook_module.determine_app_version(
            primary_node_app_version, package_manager
        )
        assert result_version == "4.4 v9"
        assert not log_mock.warning.called


def test_determine_app_version_higher_than_req_for_44v9(join_hook_module):
    # type: (JoinHookModule) -> None
    primary_node_app_version = "4.4 v9"
    for local_errata_version in ("4.4.7-842", "4.4.7-999", "4.5.0-0", "4.5", "4.6.0-0", "5.0.0-0"):
        package.version = local_errata_version
        with mock.patch.object(join_hook_module, "log") as log_mock:
            result_version = join_hook_module.determine_app_version(
                primary_node_app_version, package_manager
            )
            assert result_version == "4.4 v9"
            assert not log_mock.warning.called


@pytest.mark.parametrize(
    "roles",
    (
        [],
        ["ucs-school-multiserver"],
        ["ucs-school-singleserver"],
        ["ucs-school-replica"],
        ["ucs-school-nonedu-replica"],
        ["ucs-school-central-replica"],
    ),
    ids=role_id,
)
def test_install_veyon_app(roles, join_hook_module):
    # type: (List[str], JoinHookModule) -> None
    with mock.patch.object(join_hook_module, "log") as log_mock, mock.patch.object(
        join_hook_module, "call_cmd_locally", return_value=join_hook_module.StdoutStderr("{}", "")
    ) as call_cmd_locally_mock, mock.patch.object(join_hook_module, "ucr", ucr_mock):
        if roles in ([], ["ucs-school-singleserver"]):
            options_mock.server_role = "domaincontroller_master"
            ucr_mock.is_true.return_value = True
        else:
            options_mock.server_role = "foo"
            ucr_mock.is_true.return_value = False
        join_hook_module.install_veyon_app(options_mock, roles)
        assert log_mock.info.called
        if roles in ([], ["ucs-school-singleserver"], ["ucs-school-replica"]):
            log_mock.info.assert_called_with("Log output of the installation goes to 'appcenter.log'.")
            assert "/usr/bin/univention-app" in call_cmd_locally_mock.call_args[0]
            assert "install" in call_cmd_locally_mock.call_args[0]
            assert "ucsschool-veyon-proxy" in call_cmd_locally_mock.call_args[0]
        else:
            log_mock.info.assert_called_with(
                "Not installing 'UCS@school Veyon Proxy' app on this system role."
            )
            assert not call_cmd_locally_mock.called
