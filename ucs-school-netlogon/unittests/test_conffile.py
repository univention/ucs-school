# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

import importlib.util
import io
import os
from collections.abc import Callable
from pathlib import Path
from typing import TextIO, cast
from unittest import mock

import pytest

spec = importlib.util.spec_from_file_location("netlogon_conffile", "conffiles/ucs-school-netlogon.py")
assert spec is not None
assert spec.loader is not None
conffile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(conffile)
run_from_batch = cast("Callable[[str, TextIO, bool, str, str], None]", conffile.run_from_batch)
handler = cast("Callable[[FakeUCR, dict[str, tuple[str, str]]], None]", conffile.handler)
LOGGING = cast(str, conffile.logging)


class FakeUCR(dict[str, str]):
    def is_true(self, key: str, default: bool = False) -> bool:
        return self[key] == "true" if key in self else default


def test_batch_master_runs_an_absolute_script_by_its_path() -> None:
    fn = io.StringIO()
    run_from_batch(r"C:\scripts\logon.cmd", fn, False, "cscript", "//B")
    assert r'call "C:\scripts\logon.cmd" {}'.format(LOGGING) in fn.getvalue().splitlines()


def test_handler_replaces_the_old_masters_by_a_vbs_and_a_batch_master(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    netlogon = tmp_path / "netlogon"
    netlogon.mkdir()
    (netlogon / "old-logon.vbs").touch()
    (netlogon / "old-logon.cmd").touch()
    monkeypatch.setattr(conffile, "SAMBA_DIR", str(tmp_path))
    monkeypatch.setattr(os, "chown", mock.Mock())
    ucr = FakeUCR(
        {
            "kerberos/realm": "EXAMPLE.COM",
            "ucsschool/import/set/netlogon/script/path": "ucs-school-logon.cmd",
            "ucsschool/netlogon/vbs/options": "//B",
            "ucsschool/netlogon/shortcuts/script": r"user\ucs-school-desktop-shortcuts.cmd",
            "ucsschool/netlogon/shortcuts/script/priority": "20",
            "ucsschool/netlogon/legacy/script": "legacy.vbs",
            "ucsschool/netlogon/legacy/script/priority": "10",
        }
    )

    handler(
        ucr, {"ucsschool/import/set/netlogon/script/path": ("old-logon.vbs", "ucs-school-logon.cmd")}
    )

    assert sorted(os.listdir(netlogon)) == ["ucs-school-logon.cmd", "ucs-school-logon.vbs"]
    assert (netlogon / "ucs-school-logon.cmd").read_text() == "\n".join(
        [
            "@echo off",
            r"type nul > %TEMP%\%USERNAME%-ucs-school-netlogon.log",
            "",
            "echo running legacy.vbs " + LOGGING,
            r'cscript //B "%~dp0legacy.vbs" ' + LOGGING,
            'if errorlevel 1 msg "%USERNAME%" "legacy.vbs failed with error code %ERRORLEVEL%"',
            "",
            r"echo running user\ucs-school-desktop-shortcuts.cmd " + LOGGING,
            r'call "%~dp0user\ucs-school-desktop-shortcuts.cmd" ' + LOGGING,
            r'if errorlevel 1 msg "%USERNAME%" "user\ucs-school-desktop-shortcuts.cmd failed with '
            r'error code %ERRORLEVEL%"',
            "",
            "",
        ]
    )
