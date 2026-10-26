#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# UCS@school
#  config registry module for the netlogon script
#
# SPDX-FileCopyrightText: 2012-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

from __future__ import print_function

import contextlib
import ntpath
import os
import stat
import sys
from typing import TYPE_CHECKING, TextIO

if TYPE_CHECKING:
    from univention.config_registry import ConfigRegistry  # noqa: F401

logging = r">> %TEMP%\%USERNAME%-ucs-school-netlogon.log 2>&1"
SAMBA_DIR = "/var/lib/samba"


def printHeader(fn):
    print('Set objShell = WScript.CreateObject("WScript.Shell")', file=fn)
    print('Set objFSO = CreateObject("Scripting.FileSystemObject")', file=fn)
    print(file=fn)
    print('temp = objShell.ExpandEnvironmentStrings("%TEMP%")', file=fn)
    print('username = objShell.ExpandEnvironmentStrings("%USERNAME%")', file=fn)
    print('logfile = objFSO.BuildPath(temp, username & "-ucs-school-netlogon.log")', file=fn)
    print("baseName = objFSO.GetParentFolderName(Wscript.ScriptFullName)", file=fn)
    print(file=fn)
    print("set fh = objFSO.CreateTextFile(logfile, True)", file=fn)
    print("fh.Close", file=fn)
    print(file=fn)
    print("sub printToLog(logfile, message)", file=fn)
    print("    set fh = objFSO.OpenTextFile(logfile, 8, True)", file=fn)
    print('    fh.WriteLine("")', file=fn)
    print("    fh.WriteLine(message)", file=fn)
    print("    fh.Close", file=fn)
    print("end sub", file=fn)
    print(file=fn)


def run_cmd(script: str, fn: TextIO, window_style: str, check_return: bool) -> None:
    # The client does not run logon scripts in the netlogon share, so a relative path is resolved there.
    # WScript.Shell.Run does not interpret ">>", so cmd.exe has to perform the redirection into the log.
    print('printToLog logfile, "running %s"' % script, file=fn)
    if ntpath.isabs(script):
        print('script = "%s"' % script, file=fn)
    else:
        print('script = objFSO.BuildPath(baseName, "%s")' % script, file=fn)
    print(
        'return = objShell.Run("cmd /c """ & script & """ %s", %s, true)' % (logging, window_style),
        file=fn,
    )

    if check_return:
        print("if return <> 0  then", file=fn)
        print('    MsgBox "%s failed with error code: " & return' % script, file=fn)
        print("end if", file=fn)

    print(file=fn)
    print(file=fn)


def run_vbs(
    script: str,
    fn: TextIO,
    window_style: str,
    check_return: bool,
    vbs_interpreter: str,
    vbs_options: str,
) -> None:
    print('printToLog logfile, "running %s"' % script, file=fn)
    print('script = objFSO.BuildPath(baseName, "%s")' % script, file=fn)
    print(
        'return = objShell.run("%s %s " & script & " %s", %s, true)'
        % (
            vbs_interpreter,
            vbs_options,
            logging,
            window_style,
        ),
        file=fn,
    )

    if check_return:
        print("if return <> 0  then", file=fn)
        print('    MsgBox "%s failed with error code: " & return' % script, file=fn)
        print("end if", file=fn)

    print(file=fn)
    print(file=fn)


def print_batch_header(fn: TextIO) -> None:
    print("@echo off", file=fn)
    print(r"type nul > %TEMP%\%USERNAME%-ucs-school-netlogon.log", file=fn)
    print(file=fn)


def run_from_batch(
    script: str, fn: TextIO, check_return: bool, vbs_interpreter: str, vbs_options: str
) -> None:
    # A logon script runs with the netlogon share as %~dp0, but not as the working directory.
    path = script if ntpath.isabs(script) else "%~dp0" + script
    if script.endswith(".vbs"):
        command = '%s %s "%s"' % (vbs_interpreter, vbs_options, path)
    else:
        command = 'call "%s"' % path
    print("echo running %s %s" % (script, logging), file=fn)
    print("%s %s" % (command, logging), file=fn)
    if check_return:
        print(
            'if errorlevel 1 msg "%%USERNAME%%" "%s failed with error code %%ERRORLEVEL%%"' % script,
            file=fn,
        )
    print(file=fn)


def master_script_names(name: str) -> tuple[str, str]:
    """Both master logon scripts, a user runs the one named in their scriptpath."""
    stem = os.path.splitext(name)[0]
    return stem + ".vbs", stem + ".cmd"


def remove_master_scripts(netlogon_dirs: list[str], name: str) -> None:
    for netlogon_dir in netlogon_dirs:
        for master in master_script_names(name):
            with contextlib.suppress(OSError):
                os.remove(os.path.join(netlogon_dir, master))


def write_batch_master(
    fn: TextIO, scripts: list[str], check_return: bool, vbs_interpreter: str, vbs_options: str
) -> None:
    print_batch_header(fn)
    for script in scripts:
        if script.endswith((".cmd", ".bat", ".vbs")):
            run_from_batch(script, fn, check_return, vbs_interpreter, vbs_options)


def write_vbs_master(
    fn: TextIO,
    scripts: list[str],
    window_style: str,
    check_return: bool,
    vbs_interpreter: str,
    vbs_options: str,
) -> None:
    printHeader(fn)
    for script in scripts:
        if script.endswith((".cmd", ".bat")):
            run_cmd(script, fn, window_style, check_return)
        elif script.endswith(".vbs"):
            run_vbs(script, fn, window_style, check_return, vbs_interpreter, vbs_options)


def registered_scripts(ucr: "ConfigRegistry") -> list[str]:
    """The ucsschool/netlogon/<package>/script values, ordered by their optional /priority."""
    scripts: dict[str | int, list[str]] = {}
    for key in ucr.keys():
        parts = key.split("/")
        if (
            not key.startswith("ucsschool/netlogon/")
            or parts[3:4] != ["script"]
            or parts[4:5] == ["priority"]
        ):
            continue
        priority = ucr.get(key + "/priority", sys.maxsize)
        scripts.setdefault(priority, []).append(ucr[key] or "")
    return [script for key in sorted(scripts, key=int) for script in scripts[key]]


def write_master_scripts(
    ucr: "ConfigRegistry", netlogon_dirs: list[str], name: str, scripts: list[str]
) -> None:
    window_style = ucr.get("ucsschool/netlogon/windowStyle", "1")
    check_return = ucr.is_true("ucsschool/netlogon/checkReturn", True)
    vbs_interpreter = ucr.get("ucsschool/netlogon/vbs/interpreter", "cscript")
    vbs_options = ucr.get("ucsschool/netlogon/vbs/options", "")
    for netlogon_dir in netlogon_dirs:
        if not os.path.isdir(netlogon_dir):
            continue
        for master in master_script_names(name):
            filename = os.path.join(netlogon_dir, master)
            with open(filename, "w") as fn:
                if master.endswith(".cmd"):
                    write_batch_master(fn, scripts, check_return, vbs_interpreter, vbs_options)
                else:
                    write_vbs_master(
                        fn, scripts, window_style, check_return, vbs_interpreter, vbs_options
                    )
            os.chmod(
                filename, (stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
            )
            os.chown(filename, 0, 0)


def handler(ucr, changes):  # type: (ConfigRegistry, dict[str, tuple[str | None, str | None]]) -> None
    realm = ucr.get("kerberos/realm")
    if not realm:
        return

    # samba3 samba4
    netlogon_dirs = [
        os.path.join(SAMBA_DIR, "netlogon"),
        os.path.join(SAMBA_DIR, "sysvol", realm.lower(), "scripts"),
    ]

    old = changes.get("ucsschool/import/set/netlogon/script/path")
    if old and old[0]:
        remove_master_scripts(netlogon_dirs, old[0])

    name = ucr.get("ucsschool/import/set/netlogon/script/path", "")
    if not name:
        return
    remove_master_scripts(netlogon_dirs, name)

    scripts = registered_scripts(ucr)
    if scripts:
        write_master_scripts(ucr, netlogon_dirs, name, scripts)
