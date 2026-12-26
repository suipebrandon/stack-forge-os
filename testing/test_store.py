"""Stack Store tests. Flatpak is replaced by a recorder: nothing is installed."""
import json
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "stack-store"), str(ROOT / "runtime-manager")]
from flatpak.backend import Cancelled, Flatpak, FlatpakError, percent, size
from flatpak.permissions import describe, not_requested
from stackstore import catalog, cli

GIMP = """[Application]
name=org.gimp.GIMP

[Context]
shared=network;ipc;
sockets=x11;wayland;fallback-x11;cups;
devices=dri;
filesystems=host;xdg-config/GIMP;/tmp;xdg-run/gvfs;

[Session Bus Policy]
org.freedesktop.FileManager1=talk
"""


class FakeFlatpak:
    """Answers like flatpak and remembers what was run."""

    def __init__(self, installed=(), metadata=GIMP, error=None, missing=False):
        self.installed, self.metadata, self.error, self.missing = set(installed), metadata, error, missing
        self.commands = []

    def __call__(self, command, **options):
        assert isinstance(command, list) and not options.get("shell")
        if self.missing:
            raise FileNotFoundError("flatpak")
        self.commands.append(command)
        action = command[1]
        if action == "list":
            return subprocess.CompletedProcess(command, 0, "\n".join(self.installed), "")
        if self.error:
            return subprocess.CompletedProcess(command, 1, "", self.error)
        if action == "install":
            self.installed.add(command[-1])
        if action == "uninstall":
            self.installed.discard(command[-1])
        return subprocess.CompletedProcess(command, 0, self.metadata, "")

    def ran(self, action):
        return [command for command in self.commands if command[1] == action]


def run(fake, *words, answer="n", arch="x86_64", apps=None):
    store = cli.Store(Flatpak(fake), apps=apps, arch=arch, ask=lambda question: answer)
    return cli.main(list(words), store)


def texts(metadata):
    return {permission.text: permission.sensitive for permission in describe(metadata)}


# Catalogue

def test_catalogue_is_valid():
    apps, errors = catalog.check()
    assert errors == []
    assert len(apps) == 33
    for app in apps:
        assert app["summary"] and app["category"] and app["developer"]
        assert app["runtime"] == "wine" or app["sources"]["flatpakRef"] == app["id"]


def test_untested_apps_are_not_called_tested():
    tested = set()  # add ids here only after T-014 passes for them
    assert {app["id"] for app in catalog.check()[0] if app["compatibility"] == "verified"} == tested


def test_broken_files_are_reported_and_skipped(tmp_path):
    good = json.loads((catalog.APPS / "org.gimp.GIMP.json").read_text())
    (tmp_path / "org.gimp.GIMP.json").write_text(json.dumps(good))
    (tmp_path / "broken.json").write_text("{")
    (tmp_path / "wrong-name.json").write_text(json.dumps({**good, "id": "org.other.App"}))
    (tmp_path / "org.bad.App.json").write_text(json.dumps({**good, "id": "org.bad.App", "runtime": "wine"}))
    apps, errors = catalog.check(tmp_path)
    assert [app["id"] for app in apps] == ["org.gimp.GIMP"]
    assert len({error.split(":")[0] for error in errors}) == 3


@pytest.mark.parametrize("ref", ["--delete-data", "org.app;rm", "org.app $(id)", ""])
def test_dangerous_flatpak_names_are_rejected(ref):
    app = json.loads((catalog.APPS / "org.gimp.GIMP.json").read_text())
    assert catalog.problems({**app, "sources": {"origin": "flathub", "flatpakRef": ref}})


@pytest.mark.parametrize("name, expected", [("gimp", "org.gimp.GIMP"), ("org.gimp.GIMP", "org.gimp.GIMP"),
                                            ("VS Code", "com.visualstudio.code"), ("obs st", "com.obsproject.Studio")])
def test_find(name, expected):
    assert catalog.find(catalog.check()[0], name)["id"] == expected


@pytest.mark.parametrize("name", ["zzz", "ob"])
def test_find_refuses_to_guess(name):
    with pytest.raises(catalog.CatalogError):
        catalog.find(catalog.check()[0], name)


# Permissions

def test_permissions_in_plain_words():
    found = texts(GIMP)
    assert found["All your files"] is True
    assert found["Internet"] is False and "Printers" in found and "Temporary files" in found
    assert not any("GIMP" in text for text in found)  # already inside "all your files"
    assert describe(GIMP)[0].sensitive


def test_calculator_like_app_has_little():
    found = describe("[Context]\nshared=network;ipc;\nsockets=wayland;fallback-x11;\ndevices=dri;\n")
    assert [permission.text for permission in found] == ["Internet"]
    assert "All your files" in not_requested(found) and "Internet" not in not_requested(found)


@pytest.mark.parametrize("line, text", [
    ("filesystems=home:ro;", "All files in your home folder, read only"),
    ("filesystems=~/.ssh;", "Folder ~/.ssh"),
    ("filesystems=xdg-config;", "Settings of all your apps"),
    ("devices=all;", "Cameras, controllers and all other devices"),
    ("sockets=session-bus;", "Full control of your other apps"),
    ("sockets=x11;", "Older display system: can watch other older apps"),
    ("sockets=brand-new-thing;", "Connection: brand-new-thing"),
    ("devices=brand-new-thing;", "Device: brand-new-thing"),
])
def test_sensitive_and_unknown_permissions_are_flagged(line, text):
    assert texts(f"[Context]\n{line}\n") == {text: True}


def test_folders_negations_and_conditions():
    found = texts("[Context]\nsockets=wayland;x11;if:x11:!has-wayland;\nfilesystems=xdg-pictures:ro;xdg-music/Mixes;!home;xdg-config/app;\n")
    assert found == {"Pictures folder, read only": False, "Music folder (Mixes)": False, "Settings of app": False}


def test_escape_from_the_sandbox_is_flagged():
    assert texts("[Session Bus Policy]\norg.freedesktop.Flatpak=talk\n") == {"Run commands outside its sandbox": True}


# Commands

def test_install_shows_permissions_and_asks_first(capsys):
    fake = FakeFlatpak()
    assert run(fake, "install", "gimp", answer="n") == 1
    assert not fake.ran("install")
    assert "! All your files" in capsys.readouterr().out


def test_install_and_remove():
    fake = FakeFlatpak()
    assert run(fake, "install", "gimp", answer="y") == 0
    assert fake.ran("install") == [["flatpak", "install", "--system", "--app", "-y", "flathub", "org.gimp.GIMP"]]
    assert run(fake, "install", "gimp", answer="y") == 0
    assert len(fake.ran("install")) == 1  # already installed
    assert run(fake, "remove", "gimp", answer="n") == 1 and "org.gimp.GIMP" in fake.installed
    assert run(fake, "remove", "gimp", answer="y") == 0 and not fake.installed
    assert "--delete-data" not in fake.ran("uninstall")[0]


def test_no_install_when_permissions_cannot_be_read(capsys):
    fake = FakeFlatpak(error="error: While fetching https://dl.flathub.org: Could not resolve hostname")
    assert run(fake, "install", "gimp", "--yes") == 1
    assert not fake.ran("install")
    assert "Check your internet connection" in capsys.readouterr().err


def test_problems_are_explained(capsys):
    assert run(FakeFlatpak(missing=True), "info", "gimp") == 1
    assert "Flatpak is not installed" in capsys.readouterr().err
    assert run(FakeFlatpak(missing=True), "list") == 0
    assert run(FakeFlatpak(error='error: Remote "flathub" not found'), "info", "gimp") == 1
    assert "remote-add" in capsys.readouterr().err
    assert run(FakeFlatpak(error="error: Unable to load summary from remote flathub"), "info", "gimp") == 1
    assert "internet connection" in capsys.readouterr().err


def test_wrong_computer_and_later_stages(capsys):
    assert run(FakeFlatpak(), "install", "gimp", "-y", arch="aarch64") == 1
    windows = {"id": "windows.example", "name": "Win", "type": "windows-app", "runtime": "wine", "architecture": ["x86_64"],
               "compatibility": "experimental", "sources": {"origin": "x", "exeUrl": "https://example.org/a.exe",
               "sha256": "0" * 64, "installer": "nsis"}, "version": "1", "permissions": []}
    assert catalog.problems(windows) == []
    assert run(FakeFlatpak(), "install", "win", "-y", apps=[windows]) == 1
    assert "Stack Store window" in capsys.readouterr().err


def test_check_online_reports_missing_apps(capsys):
    assert run(FakeFlatpak(), "check", "--online") == 0
    assert run(FakeFlatpak(error="error: No such ref 'app/x' in remote flathub"), "check", "--online") == 1
    assert "Problems: 27" in capsys.readouterr().out


# Used by the Store window

def test_installed_apps_with_names():
    text = "org.gimp.GIMP\tGIMP\tEdit photos\norg.x.NoName\t\t\n\nnonsense\n"
    backend = Flatpak(run=lambda *a, **o: subprocess.CompletedProcess(a, 0, text, ""))
    assert backend.installed_apps() == {"org.gimp.GIMP": ("GIMP", "Edit photos"), "org.x.NoName": ("org.x.NoName", "")}


def test_collections_name_real_apps():
    known = {app["id"] for app in catalog.check()[0]}
    shown = json.loads((catalog.ROOT / "collections.json").read_text())
    assert set(shown) == {"studio", "start", "first", "media", "play", "launchers", "familiar"}
    assert all(ids and set(ids) <= known for ids in shown.values())


def test_windows_alternatives_name_real_apps():
    known = {app["id"] for app in catalog.check()[0]}
    swaps = json.loads((catalog.ROOT / "alternatives.json").read_text())
    assert swaps and all(set(swap) == {"windows", "app", "why"} and swap["app"] in known for swap in swaps)


@pytest.mark.parametrize("line, done", [("Installing 2/4\u2026  50%  1.2 MB/s", 38), ("Installing\u2026   0%  0 bytes/s", 0),
                                        ("Updating 3/3\u2026 \u2588\u2588 100%", 100), ("Installation complete.", None)])
def test_progress(line, done):
    assert percent(line) == done


@pytest.mark.parametrize("text, count", [("301\u00a0bytes", 301), ("1.5\u00a0GB", 1_500_000_000), ("< 20,5 MB", 20_500_000), ("", None)])
def test_sizes(text, count):
    assert size(text) == count


class FakeProcess:
    def __init__(self, lines, code):
        self.stdout, self.returncode = iter(lines), code

    def __enter__(self):
        return self

    def __exit__(self, *error):
        return False


def test_followed_install():
    lines = ["Installing 1/2\u2026 100%\n", "Installing 2/2\u2026 50%\n", "Installing 2/2\u2026 10%\n"]
    asked, seen = [], []

    def popen(command, **options):
        asked.append(command)
        return FakeProcess(lines, 0)
    Flatpak(popen=popen).install_with_progress("org.gimp.GIMP", seen.append)
    assert asked == [["flatpak", "install", "--system", "--app", "-y", "flathub", "org.gimp.GIMP"]]
    assert seen == [50, 75]
    with pytest.raises(Cancelled):
        Flatpak(popen=lambda *a, **o: FakeProcess(lines, -15)).install_with_progress("a.b", seen.append)
    with pytest.raises(FlatpakError, match="disk space"):
        Flatpak(popen=lambda *a, **o: FakeProcess(["error: No space left on device\n"], 1)).install_with_progress("a.b", seen.append)
