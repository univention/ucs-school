# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

import logging
import sys
from pathlib import Path

import pytest

sys.path.insert(1, "python")
from ucsschool.netlogon.desktop import (  # noqa: E402
    DesktopArtifacts,
    get_url_links,
    logon_script_mismatch,
    parse_windows_mode,
    remove_disabled_links,
    select_drive_mappings,
    unc_to_file_url,
    vbs_master_warning,
)

LINKS = {"Marktplatz": "dc0", "1a": "dc0"}
URL_LINKS: dict[str, dict[str, str] | None] = {
    "Univention Management Console": {
        "url": "https://dc0.example.com/univention/management/",
        "icon": r"C:\Users\Public\ucsschool\icons\univention-management-console.ico",
    },
    "Univention Portal": {
        "url": "https://dc0.example.com/",
        "icon": r"C:\Users\Public\ucsschool\icons\univention-portal.ico",
    },
}


@pytest.fixture
def artifacts() -> DesktopArtifacts:
    return DesktopArtifacts(logging.getLogger("test"))


@pytest.fixture
def user_dir(tmp_path: Path) -> Path:
    """The directory of one user in the netlogon share."""
    return tmp_path / "netlogon" / "user" / "stu1"


class TestWrite:
    def test_shortcuts_are_written_into_the_shares_folder(
        self, artifacts: DesktopArtifacts, user_dir: Path
    ) -> None:
        artifacts.write(str(user_dir), LINKS, {})
        folder = user_dir / "Eigene Shares"
        assert sorted(p.name for p in folder.iterdir()) == ["1a.URL", "Marktplatz.URL"]

    def test_links_point_at_the_share(self, artifacts: DesktopArtifacts, user_dir: Path) -> None:
        artifacts.write(str(user_dir), LINKS, {})
        path = user_dir / "Eigene Shares" / "Marktplatz.URL"
        assert path.read_bytes()[:2] == b"\xff\xfe"
        assert path.read_text(encoding="utf-16").splitlines() == [
            "[InternetShortcut]",
            "URL=file://///dc0/Marktplatz",
        ]

    def test_removing_a_user_removes_the_shortcuts(
        self, artifacts: DesktopArtifacts, user_dir: Path
    ) -> None:
        artifacts.write(str(user_dir), LINKS, {})
        artifacts.remove(str(user_dir))
        assert not user_dir.exists()

    def test_removing_an_unknown_user_is_no_error(
        self, artifacts: DesktopArtifacts, user_dir: Path
    ) -> None:
        artifacts.remove(str(user_dir))

    def test_shortcuts_of_a_removed_share_are_pruned(
        self, artifacts: DesktopArtifacts, user_dir: Path
    ) -> None:
        artifacts.write(str(user_dir), LINKS, {})
        artifacts.write(str(user_dir), {"Marktplatz": "dc0"}, {})
        folder = user_dir / "Eigene Shares"
        assert [p.name for p in folder.iterdir()] == ["Marktplatz.URL"]

    def test_files_of_the_user_are_kept(self, artifacts: DesktopArtifacts, user_dir: Path) -> None:
        artifacts.write(str(user_dir), LINKS, {})
        own_file = user_dir / "Eigene Shares" / "notes.txt"
        own_file.write_text("mine")
        artifacts.write(str(user_dir), LINKS, {})
        assert own_file.read_text() == "mine"

    def test_renamed_shares_folder_replaces_the_old_one(
        self, artifacts: DesktopArtifacts, user_dir: Path
    ) -> None:
        artifacts.write(str(user_dir), LINKS, {})
        renamed = DesktopArtifacts(logging.getLogger("test"), shares_folder_name="Shares")
        renamed.write(str(user_dir), LINKS, {})
        assert [p.name for p in user_dir.iterdir() if p.is_dir()] == ["Shares"]

    def test_disabling_shortcuts_removes_the_shares_folder(
        self, artifacts: DesktopArtifacts, user_dir: Path
    ) -> None:
        artifacts.write(str(user_dir), LINKS, {})
        disabled = DesktopArtifacts(logging.getLogger("test"), create_shortcuts=False)
        disabled.write(str(user_dir), LINKS, {})
        assert not (user_dir / "Eigene Shares").exists()

    def test_invalid_characters_are_removed_from_the_folder_name(self, user_dir: Path) -> None:
        artifacts = DesktopArtifacts(logging.getLogger("test"), shares_folder_name="My:Sh*res?")
        artifacts.write(str(user_dir), {}, {})
        assert (user_dir / "MyShres").is_dir()

    def test_folder_name_of_only_invalid_characters_falls_back_to_the_default(
        self, user_dir: Path
    ) -> None:
        artifacts = DesktopArtifacts(logging.getLogger("test"), shares_folder_name="???")
        artifacts.write(str(user_dir), LINKS, URL_LINKS)
        assert (user_dir / "Eigene Shares" / "Marktplatz.URL").exists()
        assert (user_dir / "Univention Management Console.URL").exists()


class TestUrlLinks:
    def test_url_link_is_written_to_the_desktop(
        self, artifacts: DesktopArtifacts, user_dir: Path
    ) -> None:
        artifacts.write(str(user_dir), {}, URL_LINKS)
        path = user_dir / "Univention Management Console.URL"
        assert path.read_text(encoding="utf-16").splitlines() == [
            "[InternetShortcut]",
            "URL=https://dc0.example.com/univention/management/",
            r"IconFile=C:\Users\Public\ucsschool\icons\univention-management-console.ico",
            "IconIndex=0",
        ]

    def test_disabled_url_link_is_removed(self, artifacts: DesktopArtifacts, user_dir: Path) -> None:
        stale = user_dir / "Univention Management Console.URL"
        artifacts.write(str(user_dir), {}, URL_LINKS)
        assert stale.exists()
        artifacts.write(str(user_dir), {}, {"Univention Management Console": None})
        assert not stale.exists()


class TestDrives:
    def test_drive_mappings_are_written_for_the_batch_script(
        self, artifacts: DesktopArtifacts, user_dir: Path
    ) -> None:
        artifacts.write(str(user_dir), {}, {}, {"M": r"\\dc0\Marktplatz", "K": r"\\dc0\1a"})
        assert (user_dir / "drives.txt").read_text().splitlines() == [
            r"M: \\dc0\Marktplatz",
            r"K: \\dc0\1a",
        ]

    def test_drive_mappings_of_a_previous_run_are_removed(
        self, artifacts: DesktopArtifacts, user_dir: Path
    ) -> None:
        artifacts.write(str(user_dir), {}, {}, {"K": r"\\dc0\1a"})
        artifacts.write(str(user_dir), {}, {}, {})
        assert not (user_dir / "drives.txt").exists()


class TestSelectDriveMappings:
    def test_first_share_keeps_the_letter(self) -> None:
        mappings = {
            "Marktplatz": {"server": "dc0", "letter": "M"},
            "1a": {"server": "dc0", "letter": "K"},
            "2b": {"server": "dc0", "letter": "K"},
        }
        assert select_drive_mappings(mappings, logging.getLogger("test")) == {
            "M": r"\\dc0\Marktplatz",
            "K": r"\\dc0\1a",
        }

    def test_letter_taken_by_another_server_is_reported(self, caplog: pytest.LogCaptureFixture) -> None:
        mappings = {"1a": {"server": "dc0", "letter": "K"}, "3c": {"server": "dc1", "letter": "K"}}
        assert select_drive_mappings(mappings, logging.getLogger("test")) == {"K": r"\\dc0\1a"}
        assert "already in use" in caplog.text

    def test_share_without_letter_is_not_mapped(self) -> None:
        assert select_drive_mappings({"1a": {"server": "dc0"}}, logging.getLogger("test")) == {}


class TestUncToFileUrl:
    def test_non_ascii_stays_unescaped(self) -> None:
        assert unc_to_file_url("\\\\dc0\\Klasse-\u00d6ffentlich") == (
            "file://///dc0/Klasse-\u00d6ffentlich"
        )

    @pytest.mark.parametrize(
        "name,expected",
        [
            ("a b", "a%20b"),
            ("100%", "100%25"),
            ("a#b", "a%23b"),
            ("a?b", "a%3Fb"),
        ],
    )
    def test_url_syntax_is_escaped(self, name: str, expected: str) -> None:
        assert unc_to_file_url("\\\\dc0\\" + name) == "file://///dc0/" + expected


class TestParseWindowsMode:
    @pytest.mark.parametrize("value", ["shortcuts", " Shortcuts\n"])
    def test_value_is_normalized(self, value: str) -> None:
        assert parse_windows_mode(value) == "shortcuts"

    def test_unknown_value_is_rejected(self) -> None:
        assert parse_windows_mode("vbs") is None


class TestLogonScriptMismatch:
    @pytest.mark.parametrize(
        "mode,logon_script",
        [("shortcuts", r"user\ucs-school-desktop-shortcuts.cmd"), ("netlogon", r"user\%USERNAME%.vbs")],
    )
    def test_matching_script_is_accepted(self, mode: str, logon_script: str) -> None:
        assert logon_script_mismatch(mode, logon_script) is None

    def test_shortcuts_mode_names_the_script_to_set(self) -> None:
        message = logon_script_mismatch("shortcuts", r"user\%USERNAME%.vbs")
        assert message is not None
        assert r"script=user\ucs-school-desktop-shortcuts.cmd" in message

    def test_shortcuts_script_without_the_mode_names_the_mode_to_set(self) -> None:
        message = logon_script_mismatch("netlogon", r"user\UCS-School-Desktop-Shortcuts.cmd")
        assert message is not None
        assert "windows/mode=shortcuts" in message


class TestVbsMasterWarning:
    def test_shortcuts_mode_with_a_vbs_master_names_the_batch_master(self) -> None:
        message = vbs_master_warning("shortcuts", "UCS-School-Logon.VBS")
        assert message is not None
        assert "script/path=ucs-school-logon.cmd" in message

    @pytest.mark.parametrize(
        "mode,master_script",
        [("shortcuts", "ucs-school-logon.cmd"), ("netlogon", "ucs-school-logon.vbs")],
    )
    def test_no_warning_without_vbscript_or_in_the_netlogon_mode(
        self, mode: str, master_script: str
    ) -> None:
        assert vbs_master_warning(mode, master_script) is None


class TestGetUrlLinks:
    def test_links_point_at_the_local_icons(self) -> None:
        links = get_url_links(
            "https://dc0.example.com/univention/management/", "https://dc0.example.com/"
        )
        assert links == URL_LINKS

    def test_link_without_url_is_marked_for_removal(self) -> None:
        links = get_url_links(None, None)
        assert links == {"Univention Management Console": None, "Univention Portal": None}


class TestRemoveDisabledLinks:
    @pytest.mark.parametrize(
        "disabled,expected",
        [
            ({"dc0": ["all"]}, {}),
            ({"dc0": ["Markt"]}, {"1a": "dc0"}),
            ({"dc1": ["all"]}, LINKS),
        ],
    )
    def test_links_are_filtered_per_server(
        self, disabled: dict[str, list[str]], expected: dict[str, str]
    ) -> None:
        assert remove_disabled_links(LINKS, disabled) == expected
