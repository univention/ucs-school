# Univention UCS@school
#
# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

"""
Creation of the Windows desktop shortcuts of a user on the file server.

Instead of generating a per user VBScript that a Windows client runs at logon,
the shortcuts are written into a per user directory in the netlogon share, next
to the scripts the netlogon mode generates. A fixed batch script,
:file:`ucs-school-desktop-shortcuts.cmd`, copies them from there to the local
desktop at logon.

The netlogon share is used rather than the home share of the user, because the
home directory is only created at the first logon (:envvar:`homedir/create`),
so the shortcuts of a new user would never be written in time. The per user
directory is readable by every domain user, exactly like the per user VBScript
next to it.

The desktop deliberately stays local: redirecting it into the home share would
make it unavailable during a cached logon or while the file server is down.

Shortcuts are written as ``.url`` files. A ``.lnk`` file cannot be used: the
shell takes the target of a ``.lnk`` from a shell item ID list of the network
provider, which cannot be generated without the client.

Only the shortcuts to the shares of a user, the link to the UMC and the drive
mappings of the common and class shares are created. Everything the netlogon
script does beyond that needs a script on the client and is left to a group policy.

See the UCR variable :envvar:`ucsschool/userlogon/windows/mode`.
"""

import os
import re
import shutil
from typing import Protocol

URL_SUFFIX = ".URL"
DRIVES_FILE = "drives.txt"

# Windows reads .url files in the ANSI code page of the client unless they
# carry a UTF-16 BOM, which mangles any non-ASCII share name.
UTF16_BOM = "﻿"

# Percent escapes in a file: URL are decoded in the ANSI code page of the
# client, so only characters that would change the meaning of the URL are
# escaped. Everything else is written as it is and read back from the BOM.
URL_ESCAPES = {"%": "%25", "#": "%23", "?": "%3F", " ": "%20"}

DIR_MODE = 0o755
FILE_MODE = 0o644

# Windows resolves the IconFile of a .url only from a local absolute path. A
# UNC path is ignored even when it is reachable, and environment variables are
# not expanded, so the batch script copies the icons out of the netlogon share
# to this fixed directory, which a logged on user may write to.
CLIENT_ICON_DIR = r"C:\Users\Public\ucsschool\icons"

WINDOWS_MODE_NETLOGON = "netlogon"
WINDOWS_MODE_SHORTCUTS = "shortcuts"
WINDOWS_MODES = (WINDOWS_MODE_NETLOGON, WINDOWS_MODE_SHORTCUTS)

UMC_LINK_NAME = "Univention Management Console"


def parse_windows_mode(value: str) -> str | None:
    """Normalize ``ucsschool/userlogon/windows/mode``, or return None if it is invalid."""
    mode = value.strip().lower()
    return mode if mode in WINDOWS_MODES else None


def get_url_links(umc_link: str | None) -> dict[str, dict[str, str] | None]:
    """
    Collect the ``.URL`` shortcuts of a user, given the UMC URL if they get the link.
    A value of None marks a shortcut that has to be removed if it still exists.
    """
    if not umc_link:
        return {UMC_LINK_NAME: None}
    icon = "{}\\univention-management-console.ico".format(CLIENT_ICON_DIR)
    return {UMC_LINK_NAME: {"url": umc_link, "icon": icon}}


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


def unc_to_file_url(unc_path: str) -> str:
    """Convert ``\\\\server\\share`` into the ``file:`` URL of a ``.url`` shortcut."""
    path = "".join(URL_ESCAPES.get(char, char) for char in unc_path.lstrip("\\"))
    return "file://///" + path.replace("\\", "/")


class DesktopArtifacts:
    """Writes the shortcuts of a user into the directory copied to their desktop."""

    def __init__(
        self, logger: Logger, shares_folder_name: str = "Eigene Shares", create_shortcuts: bool = True
    ) -> None:
        self.log: Logger = logger
        self.shares_folder_name: str = shares_folder_name.translate(str.maketrans("", "", r'\/:*?"<>|'))
        self.create_shortcuts: bool = create_shortcuts

    def write(
        self,
        user_dir: str,
        links: dict[str, str],
        url_links: dict[str, dict[str, str] | None],
        drives: dict[str, str] | None = None,
    ) -> None:
        """
        (Re)create the desktop shortcuts and drive mappings of one user.

        :param user_dir: str: directory of the user in the netlogon share
        :param links: dict: share name -> server name
        :param url_links: dict: file name -> {"url": ..., "icon": ...} or None
        :param drives: dict: drive letter -> UNC path, mapped by the batch script
        """
        self._mkdir(user_dir)
        self._remove_stale_folders(user_dir)
        self._write_drives(os.path.join(user_dir, DRIVES_FILE), drives or {})
        for name, link in url_links.items():
            path = os.path.join(user_dir, name + URL_SUFFIX)
            if link:
                self._write_url(path, link["url"], link.get("icon"))
            elif os.path.exists(path):
                os.remove(path)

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
            if os.path.exists(path):
                os.remove(path)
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
