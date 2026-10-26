# Univention UCS@school
#
# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

"""
Desktop shortcuts of a user in the netlogon share, copied by :file:`ucs-school-desktop-shortcuts.cmd`.

Not the home share: it only exists after the first logon. Not ``.lnk`` files: their target is a
shell item ID list that only the client can generate.
"""

import contextlib
import os
import re
import shutil
from typing import Protocol

URL_SUFFIX = ".URL"
DRIVES_FILE = "drives.txt"

# Windows reads .url files in the ANSI code page of the client unless they
# carry a UTF-16 BOM, which mangles any non-ASCII share name.
UTF16_BOM = "﻿"

# Percent escapes are decoded in the ANSI code page of the client, so only URL syntax is escaped;
# everything else is written as it is and read back through the BOM.
URL_ESCAPES = {"%": "%25", "#": "%23", "?": "%3F", " ": "%20"}

DIR_MODE = 0o755
FILE_MODE = 0o644

# Windows takes the IconFile of a .url only from a local absolute path, no UNC path or variable,
# so the batch script copies the icons here.
CLIENT_ICON_DIR = r"C:\Users\Public\ucsschool\icons"

WINDOWS_MODE_NETLOGON = "netlogon"
WINDOWS_MODE_SHORTCUTS = "shortcuts"
WINDOWS_MODES = (WINDOWS_MODE_NETLOGON, WINDOWS_MODE_SHORTCUTS)
SHORTCUTS_SCRIPT = "ucs-school-desktop-shortcuts.cmd"

DEFAULT_SHARES_FOLDER_NAME = "Eigene Shares"

UMC_LINK_NAME = "Univention Management Console"
PORTAL_LINK_NAME = "Univention Portal"


def parse_windows_mode(value: str) -> str | None:
    """Normalize ``ucsschool/userlogon/windows/mode``, or return None if it is invalid."""
    mode = value.strip().lower()
    return mode if mode in WINDOWS_MODES else None


def logon_script_mismatch(mode: str, logon_script: str) -> str | None:
    """Explain why the logon script of the Windows clients does not match the mode, if it does not."""
    runs_shortcuts_script = logon_script.strip().lower().endswith(SHORTCUTS_SCRIPT)
    if mode == WINDOWS_MODE_SHORTCUTS and not runs_shortcuts_script:
        return (
            "the desktop shortcuts are written for ucsschool/userlogon/windows/mode=shortcuts, but "
            "Windows clients run '{}' at logon and do not receive them - set "
            "ucsschool/netlogon/ucs-school-netlogon-user-logonscripts/script=user\\{}".format(
                logon_script, SHORTCUTS_SCRIPT
            )
        )
    if mode == WINDOWS_MODE_NETLOGON and runs_shortcuts_script:
        return (
            "Windows clients run '{}' at logon, but no desktop shortcuts are written for it - set "
            "ucsschool/userlogon/windows/mode=shortcuts".format(logon_script)
        )
    return None


def vbs_master_warning(mode: str, master_script: str) -> str | None:
    """Explain that the clients still run a VBScript master logon script in the shortcuts mode."""
    if mode == WINDOWS_MODE_SHORTCUTS and master_script.lower().endswith(".vbs"):
        return (
            "Windows clients start the logon scripts through the VBScript '{}' - set "
            "ucsschool/import/set/netlogon/script/path=ucs-school-logon.cmd and change the "
            "script path of the existing users to run them without VBScript".format(master_script)
        )
    return None


def get_url_links(umc_link: str | None, portal_link: str | None) -> dict[str, dict[str, str] | None]:
    """
    Collect the ``.URL`` shortcuts of a user, given the URL of each link they get.
    A value of None marks a shortcut that has to be removed if it still exists.
    """
    links = {
        UMC_LINK_NAME: (umc_link, "univention-management-console.ico"),
        PORTAL_LINK_NAME: (portal_link, "univention-portal.ico"),
    }
    return {
        name: {"url": url, "icon": "{}\\{}".format(CLIENT_ICON_DIR, icon)} if url else None
        for name, (url, icon) in links.items()
    }


def remove_disabled_links(
    links: dict[str, str], disabled_share_links: dict[str, list[str]]
) -> dict[str, str]:
    """Drop the share links excluded by ``ucsschool/userlogon/disabled_share_links/<server>``."""
    result: dict[str, str] = {}
    for share, server in links.items():
        patterns = disabled_share_links.get(server, [])
        if "all" in patterns or any(re.match(pattern, share) for pattern in patterns):
            continue
        result[share] = server
    return result


class Logger(Protocol):
    def info(self, msg: str, *args: object) -> None: ...

    def warning(self, msg: str, *args: object) -> None: ...

    def error(self, msg: str, *args: object) -> None: ...


def select_drive_mappings(mappings: dict[str, dict[str, str]], log: Logger) -> dict[str, str]:
    """Pick one share per drive letter, the first one wins: ``{"K": "\\\\server\\share"}``."""
    taken: dict[str, tuple[str, str]] = {}
    for share, mapping in mappings.items():
        letter = mapping.get("letter")
        if not letter:
            continue
        if letter in taken:
            if taken[letter][0] != mapping["server"]:
                log.warning(
                    "the assigned letter %r for share \\\\%s\\%s is already in use by server %r",
                    letter,
                    mapping["server"],
                    share,
                    taken[letter][0],
                )
            continue
        taken[letter] = (mapping["server"], share)
    return {letter: "\\\\{}\\{}".format(server, share) for letter, (server, share) in taken.items()}


def windows_folder_name(name: str) -> str:
    """Remove the characters Windows forbids in a folder name, falling back to the default name."""
    return name.translate(str.maketrans("", "", r'\/:*?"<>|')) or DEFAULT_SHARES_FOLDER_NAME


def unc_to_file_url(unc_path: str) -> str:
    """Convert ``\\\\server\\share`` into the ``file:`` URL of a ``.url`` shortcut."""
    path = "".join(URL_ESCAPES.get(char, char) for char in unc_path.lstrip("\\"))
    return "file://///" + path.replace("\\", "/")


class DesktopArtifacts:
    """Writes the shortcuts of a user into the directory copied to their desktop."""

    def __init__(
        self,
        logger: Logger,
        shares_folder_name: str = DEFAULT_SHARES_FOLDER_NAME,
        create_shortcuts: bool = True,
    ) -> None:
        self.log: Logger = logger
        self.shares_folder_name: str = windows_folder_name(shares_folder_name)
        self.create_shortcuts: bool = create_shortcuts

    def write(
        self,
        user_dir: str,
        links: dict[str, str],
        url_links: dict[str, dict[str, str] | None],
        drives: dict[str, str] | None = None,
    ) -> None:
        """(Re)create the shortcuts and drive mappings of one user in their netlogon directory."""
        self._mkdir(user_dir)
        self._remove_stale_folders(user_dir)
        self._write_drives(os.path.join(user_dir, DRIVES_FILE), drives or {})
        for name, link in url_links.items():
            path = os.path.join(user_dir, name + URL_SUFFIX)
            if link:
                self._write_url(path, link["url"], link.get("icon"))
            else:
                _remove_file(path)

        if not self.create_shortcuts:
            return

        shares_folder = os.path.join(user_dir, self.shares_folder_name)
        self._mkdir(shares_folder)
        self._prune(shares_folder)

        for share, server in links.items():
            self._write_url(
                os.path.join(shares_folder, share + URL_SUFFIX),
                unc_to_file_url("\\\\{}\\{}".format(server, share)),
                None,
            )
        self.log.info("wrote %d desktop shortcuts to %r", len(links), shares_folder)

    def remove(self, user_dir: str) -> None:
        """Remove the shortcuts of a user that no longer exists."""
        if os.path.isdir(user_dir):
            self.log.info("deleting desktop shortcuts %s...", user_dir)
            shutil.rmtree(user_dir)

    def _mkdir(self, path: str) -> None:
        if not os.path.isdir(path):
            os.makedirs(path, DIR_MODE)

    def _remove_stale_folders(self, user_dir: str) -> None:
        """Remove folders of a previous shares folder name, the batch script mirrors every folder."""
        keep = self.shares_folder_name if self.create_shortcuts else None
        for entry in os.scandir(user_dir):
            if entry.is_dir() and entry.name != keep:
                shutil.rmtree(entry.path)

    def _prune(self, shares_folder: str) -> None:
        """Remove the shortcuts of a previous run, leaving other files alone."""
        for name in os.listdir(shares_folder):
            if not name.upper().endswith(URL_SUFFIX):
                continue
            path = os.path.join(shares_folder, name)
            try:
                os.remove(path)
            except EnvironmentError as exc:
                self.log.error("failed to remove %r: %s", path, exc)
                raise

    def _write_drives(self, path: str, drives: dict[str, str]) -> None:
        if not drives:
            _remove_file(path)
            return
        with open(path, "w", encoding="utf-8", newline="\r\n") as fp:
            fp.writelines("{}: {}\n".format(letter, unc) for letter, unc in drives.items())
        os.chmod(path, FILE_MODE)

    def _write_url(self, path: str, url: str, icon_file: str | None) -> None:
        content = ["[InternetShortcut]", "URL={}".format(url)]
        if icon_file:
            content.extend(["IconFile={}".format(icon_file), "IconIndex=0"])
        data = (UTF16_BOM + "\r\n".join(content) + "\r\n").encode("utf-16-le")
        with open(path, "wb") as fp:
            fp.write(data)
        os.chmod(path, FILE_MODE)


def _remove_file(path: str) -> None:
    with contextlib.suppress(FileNotFoundError):
        os.remove(path)
