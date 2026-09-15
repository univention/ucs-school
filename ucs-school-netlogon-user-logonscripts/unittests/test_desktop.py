# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

import logging
import sys

import pytest

sys.path.insert(1, "python")
from ucsschool.netlogon.desktop import DesktopArtifacts, unc_to_file_url  # noqa: E402

LINKS = {"Marktplatz": "dc0", "1a": "dc0"}
URL_LINKS = {
    "Univention Management Console": {
        "url": "https://dc0.example.com/univention/management/",
        "icon": r"C:\Users\Public\ucsschool\icons\univention-management-console.ico",
    },
}


@pytest.fixture
def artifacts():
    return DesktopArtifacts(logging.getLogger("test"))


@pytest.fixture
def user_dir(tmp_path):
    """The directory of one user in the netlogon share."""
    return tmp_path / "netlogon" / "user" / "stu1"


class TestWrite:
    def test_shortcuts_are_written_into_the_shares_folder(self, artifacts, user_dir):
        artifacts.write(str(user_dir), LINKS, {})
        folder = user_dir / "Eigene Shares"
        assert sorted(p.name for p in folder.iterdir()) == ["1a.URL", "Marktplatz.URL"]

    def test_links_point_at_the_share(self, artifacts, user_dir):
        artifacts.write(str(user_dir), LINKS, {})
        path = user_dir / "Eigene Shares" / "Marktplatz.URL"
        # Windows reads the file in the ANSI code page of the client without a BOM
        assert path.read_bytes()[:2] == b"\xff\xfe"
        assert path.read_text(encoding="utf-16").splitlines() == [
            "[InternetShortcut]",
            "URL=file://///dc0/Marktplatz",
        ]

    def test_the_user_directory_is_created(self, artifacts, user_dir):
        artifacts.write(str(user_dir), LINKS, {})
        assert user_dir.is_dir()

    def test_removing_a_user_removes_the_shortcuts(self, artifacts, user_dir):
        artifacts.write(str(user_dir), LINKS, {})
        artifacts.remove(str(user_dir))
        assert not user_dir.exists()

    def test_removing_an_unknown_user_is_no_error(self, artifacts, user_dir):
        artifacts.remove(str(user_dir))

    def test_shortcuts_of_a_removed_share_are_pruned(self, artifacts, user_dir):
        artifacts.write(str(user_dir), LINKS, {})
        artifacts.write(str(user_dir), {"Marktplatz": "dc0"}, {})
        folder = user_dir / "Eigene Shares"
        assert [p.name for p in folder.iterdir()] == ["Marktplatz.URL"]

    def test_files_of_the_user_are_kept(self, artifacts, user_dir):
        artifacts.write(str(user_dir), LINKS, {})
        own_file = user_dir / "Eigene Shares" / "notes.txt"
        own_file.write_text("mine")
        artifacts.write(str(user_dir), LINKS, {})
        assert own_file.read_text() == "mine"

    def test_shortcuts_can_be_disabled(self, user_dir):
        artifacts = DesktopArtifacts(logging.getLogger("test"), create_shortcuts=False)
        artifacts.write(str(user_dir), LINKS, {})
        assert not (user_dir / "Eigene Shares").exists()

    def test_invalid_characters_are_removed_from_the_folder_name(self, user_dir):
        artifacts = DesktopArtifacts(logging.getLogger("test"), shares_folder_name="My:Sh*res?")
        artifacts.write(str(user_dir), {}, {})
        assert (user_dir / "MyShres").is_dir()


class TestUrlLinks:
    def test_url_link_is_written_to_the_desktop(self, artifacts, user_dir):
        artifacts.write(str(user_dir), {}, URL_LINKS)
        path = user_dir / "Univention Management Console.URL"
        assert path.read_text(encoding="utf-16").splitlines() == [
            "[InternetShortcut]",
            "URL=https://dc0.example.com/univention/management/",
            r"IconFile=C:\Users\Public\ucsschool\icons\univention-management-console.ico",
            "IconIndex=0",
        ]

    def test_disabled_url_link_is_not_written(self, artifacts, user_dir):
        artifacts.write(str(user_dir), {}, {"Univention Management Console": None})
        assert not (user_dir / "Univention Management Console.URL").exists()

    def test_disabled_url_link_is_removed(self, artifacts, user_dir):
        stale = user_dir / "Univention Management Console.URL"
        artifacts.write(str(user_dir), {}, URL_LINKS)
        assert stale.exists()
        artifacts.write(str(user_dir), {}, {"Univention Management Console": None})
        assert not stale.exists()


class TestUncToFileUrl:
    def test_share_root(self):
        assert unc_to_file_url(r"\\dc0\Marktplatz") == "file://///dc0/Marktplatz"

    def test_non_ascii_stays_unescaped(self):
        # percent escapes are decoded in the ANSI code page of the client, the
        # UTF-16 BOM of the file carries the character instead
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
    def test_url_syntax_is_escaped(self, name, expected):
        assert unc_to_file_url("\\\\dc0\\" + name) == "file://///dc0/" + expected
