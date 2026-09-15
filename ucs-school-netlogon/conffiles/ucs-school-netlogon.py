#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# UCS@school
#  config registry module for the netlogon script
#
# SPDX-FileCopyrightText: 2012-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

from __future__ import print_function

import ntpath
import os
import stat
import sys
from typing import TextIO

logging = r">> %TEMP%\%USERNAME%-ucs-school-netlogon.log 2>&1"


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


def handler(configRegistry, changes):
    if not configRegistry.get("kerberos/realm"):
        return

    # samba3 samba4
    netlogonDirs = [
        "/var/lib/samba/netlogon",
        "/var/lib/samba/sysvol/%s/scripts" % configRegistry.get("kerberos/realm").lower(),
    ]

    # delete old ucsschool/import/set/netlogon/script/path
    old = changes.get("ucsschool/import/set/netlogon/script/path", "")
    if old and len(old) > 0 and old[0]:
        for netlogonDir in netlogonDirs:
            oldScript = os.path.join(netlogonDir, old[0])
            if os.path.isfile(oldScript):
                try:
                    os.remove(oldScript)
                except EnvironmentError:
                    pass

    # netlogon script name
    netlogonScript = configRegistry.get("ucsschool/import/set/netlogon/script/path", "")
    if not netlogonScript:
        return

    # remove netlogon script
    for netlogonDir in netlogonDirs:
        netlogon = os.path.join(netlogonDir, netlogonScript)
        if os.path.isfile(netlogon):
            try:
                os.remove(netlogon)
            except EnvironmentError:
                pass

    # get ucr vars and save script in scripts
    #   ucsschool/netlogon/<Paketname>/script=demo.cmd
    #   ucsschool/netlogon/<Paketname>/script/priority=10 - optional
    scripts = {}
    prefix = "ucsschool/netlogon/"
    for key in configRegistry.keys():
        if key and key.startswith(prefix):
            tmp = key.split("/")
            if len(tmp) > 3 and tmp[3] == "script":
                if len(tmp) > 4 and tmp[4] == "priority":
                    continue
                script = configRegistry[key]
                priority = configRegistry.get(key + "/priority", sys.maxsize)
                if not scripts.get(priority):
                    scripts[priority] = []
                scripts[priority].append(script)

    # get config
    windowStyle = configRegistry.get("ucsschool/netlogon/windowStyle", "1")
    checkReturn = configRegistry.is_true("ucsschool/netlogon/checkReturn", True)
    vbsInt = configRegistry.get("ucsschool/netlogon/vbs/interpreter", "cscript")
    vbsOpts = configRegistry.get("ucsschool/netlogon/vbs/options", "")

    # nothing to write
    if not scripts:
        return

    # write logon script(s)
    for netlogonDir in netlogonDirs:
        if os.path.isdir(netlogonDir):
            filename = os.path.join(netlogonDir, netlogonScript)
            fn = open(filename, "w")
            printHeader(fn)
            for key in sorted(scripts.keys(), key=int):
                for script in scripts[key]:
                    if script.endswith((".cmd", ".bat")):
                        run_cmd(script, fn, windowStyle, checkReturn)
                    elif script.endswith(".vbs"):
                        run_vbs(script, fn, windowStyle, checkReturn, vbsInt, vbsOpts)
                    else:
                        # hmm, do nothing
                        pass
            fn.close()
            os.chmod(
                filename, (stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
            )
            os.chown(filename, 0, 0)
