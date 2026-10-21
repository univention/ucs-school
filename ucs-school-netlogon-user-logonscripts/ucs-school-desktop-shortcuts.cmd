@echo off
rem Univention UCS@school
rem
rem SPDX-FileCopyrightText: 2026 Univention GmbH
rem SPDX-License-Identifier: AGPL-3.0-only
rem
rem Copies the shortcuts of ucs-school-user-logonscript to the local desktop,
rem which stays local so that a cached logon still has it.
rem
rem Enabled with ucsschool/userlogon/windows/mode=shortcuts.

setlocal

rem This script lives next to the per user directories it reads, so it needs
rem neither the netlogon path nor the home share of the user.
set "SRC=%~dp0%USERNAME%"

if not exist "%SRC%\" goto :end

rem Each subdirectory is one desktop folder owned by UCS@school. Its name is taken from
rem the directory, never written here, which keeps it out of the console code page.
for /d %%d in ("%SRC%\*") do (
	robocopy "%%~fd" "%USERPROFILE%\Desktop\%%~nxd" /MIR /NJH /NJS /NP /NDL /R:1 /W:1 >nul 2>&1
)

rem Shortcuts that belong directly on the desktop are copied, not mirrored:
rem the desktop also holds files of the user.
robocopy "%SRC%" "%USERPROFILE%\Desktop" *.URL /NJH /NJS /NP /NDL /R:1 /W:1 >nul 2>&1

rem Windows takes the IconFile of a .url only from a local absolute path, which must
rem match CLIENT_ICON_DIR in ucsschool/netlogon/desktop.py.
robocopy "%~dp0." "C:\Users\Public\ucsschool\icons" *.ico /NJH /NJS /NP /NDL /R:1 /W:1 >nul 2>&1

rem One "K: \\server\share" per line, mapped at every logon so a renamed class share follows.
rem <nul: otherwise net use waits in the hidden window for credentials when a share refuses access.
rem A drive already on the letter is only removed when the new target is reachable.
if exist "%SRC%\drives.txt" for /f "usebackq tokens=1,*" %%a in ("%SRC%\drives.txt") do (
	if exist "%%b\" net use %%a /delete /y <nul >nul 2>&1
	net use %%a "%%b" /persistent:no <nul >nul 2>&1
)

:end
rem robocopy reports copied files with exit code 1, which the netlogon script
rem would report as a failure.
endlocal
exit /b 0
