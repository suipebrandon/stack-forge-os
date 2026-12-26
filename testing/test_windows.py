"""Windows engine tests. Nothing is downloaded and no Windows program runs.

The parts that need a real engine were tested by hand with a real Flatpak
sandbox (see TESTPLAN T-018).
"""
import hashlib
import json
import pathlib
import struct
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "runtime-manager"))
from flatpak.backend import Cancelled, FlatpakError
from wine import backend, files
from wine.backend import ENGINE_REF, Windows, fetch

APP = {"id": "windows.demo", "name": "Demo", "summary": "A demo", "version": "2", "runtime": "wine",
       "sources": {"exeUrl": "https://example.org/demo.exe", "sha256": "0" * 64, "installer": "nsis",
                   "program": "C:\\program files\\Demo\\DEMO.exe"}}


class FakeFlatpak:
    def __init__(self, engine=True):
        self.engine, self.followed = engine, []

    def _read(self, *args):
        return ENGINE_REF.removeprefix("app/") + "\n" if self.engine else "\n"

    def _follow(self, args, progress, started):
        self.followed.append(args)
        self.engine = True
        progress(100)


class Computer:
    """Plays the engine: makes a small Windows folder, and a program when a setup file runs."""

    def __init__(self, leaves="Program Files/Demo/demo.exe", code=0):
        self.leaves, self.code, self.commands = leaves, code, []

    def __call__(self, command, **options):
        self.commands.append(command)
        if command[0] == "cp":
            import shutil
            shutil.copytree(command[-2], command[-1], symlinks=True)
        elif "wineboot" in command:
            where = pathlib.Path(next(a for a in command if a.startswith("--env=WINEPREFIX=")).split("=", 2)[2])
            (where / "drive_c/users/me/Documents").mkdir(parents=True)
            (where / "drive_c/windows").mkdir()
            (where / "system.reg").touch()
        elif any("setup." in part for part in command) and self.leaves:
            where = pathlib.Path(next(a for a in command if a.startswith("--env=WINEPREFIX=")).split("=", 2)[2])
            program = where / "drive_c" / self.leaves
            program.parent.mkdir(parents=True, exist_ok=True)
            program.write_bytes(b"MZ program")
        return self

    def wait(self):
        return self.code if any("setup." in part for part in self.commands[-1]) else 0

    def poll(self):
        return 0


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setattr(backend, "documents", lambda: tmp_path / "Documents")
    return tmp_path


def make(home, computer=None, flatpak=None, **options):
    got = lambda url, target, sha, progress, stopped: target.write_bytes(b"MZ setup")  # noqa: E731
    return Windows([APP], flatpak or FakeFlatpak(), popen=computer or Computer(), get=got, opener="/opt/my store/open", **options)


def test_install_makes_a_space_and_a_menu_entry(home):
    computer, flatpak, seen = Computer(), FakeFlatpak(engine=False), []
    windows = make(home, computer, flatpak)
    windows.install_with_progress("windows.demo", seen.append)
    assert flatpak.followed == [["install", "--system", "-y", "flathub", ENGINE_REF]]
    assert seen == sorted(seen) and seen[-1] == 97
    assert windows.installed_apps() == {"windows.demo": ("Demo", "A demo")}
    note = json.loads((windows.space("windows.demo") / "app.json").read_text())
    assert note["program"] == "windows/drive_c/Program Files/Demo/demo.exe"
    entry = (home / "data/applications/stackforge-windows.demo.desktop").read_text()
    assert 'Exec="/opt/my store/open" windows.demo' in entry and "wine" not in entry.lower()
    assert "NoDisplay=true" in (home / "data/applications/org.winehq.Wine.desktop").read_text()
    assert "/S" in computer.commands[-1] and backend.QUIET in computer.commands[-1]  # may never wait for ever
    documents = windows.space("windows.demo") / "windows/drive_c/users/me/Documents"
    assert documents.is_symlink() and documents.resolve() == home / "Documents/Windows apps"


def test_an_app_reaches_only_its_space_and_one_folder(home):
    windows = make(home)
    command = windows.command(windows.space("windows.demo"), "x.exe")
    assert "--sandbox" in command
    assert [part for part in command if part.startswith("--filesystem=")] == [
        f"--filesystem={windows.space('windows.demo')}", f"--filesystem={home}/Documents/Windows apps"]
    assert [part for part in command if part.startswith("--device=")] == ["--device=dri"]  # no camera


def test_a_failed_install_leaves_nothing(home):
    windows = make(home, Computer(leaves=None, code=1))
    with pytest.raises(FlatpakError, match="did not finish"):
        windows.install_with_progress("windows.demo", lambda percent: None)
    assert windows.installed_apps() == {} and not windows.space("windows.demo").exists()


def test_stop(home):
    windows = make(home)
    with pytest.raises(Cancelled):
        windows.install_with_progress("windows.demo", lambda percent: None, started=lambda job: job.terminate())
    assert not windows.space("windows.demo").exists()


def test_update_keeps_the_app_when_it_fails(home):
    windows = make(home)
    windows.install_with_progress("windows.demo", lambda percent: None)
    assert windows.updates() == {}
    windows.apps["windows.demo"] = {**APP, "version": "3"}
    assert windows.updates() == {"windows.demo": 0}
    windows._get = lambda *a: (_ for _ in ()).throw(FlatpakError("offline"))
    with pytest.raises(FlatpakError):
        windows.update_with_progress("windows.demo", lambda percent: None)
    assert windows.installed_apps()


def test_own_files(home, tmp_path):
    windows = make(home)
    program = tmp_path / "Cool Tool.exe"
    program.write_bytes(b"MZ" + bytes(100))
    chosen = windows.choose(program)
    assert chosen["name"] == "Cool Tool" and chosen["id"].startswith("windows.file.cool-tool-")
    windows.install_with_progress(chosen["id"], lambda percent: None)
    assert windows.installed_apps()[chosen["id"]][0] == "Cool Tool"
    for bad, data in (("a.exe", b"#!/bin/sh"), ("b.msi", b"MSI?"), ("empty.exe", b"")):
        (tmp_path / bad).write_bytes(data)
        with pytest.raises(FlatpakError, match="not a Windows app"):
            windows.choose(tmp_path / bad)
    with pytest.raises(FlatpakError, match="could not be read"):
        windows.choose(tmp_path / "missing.exe")


def test_remove_deletes_the_space_but_not_shared_files(home):
    windows = make(home)
    windows.install_with_progress("windows.demo", lambda percent: None)
    letter = home / "Documents/Windows apps/letter.txt"
    letter.write_text("keep me")
    with windows._lock("windows.demo"):
        with pytest.raises(FlatpakError, match="Demo is open"):
            windows.remove_quietly("windows.demo")
    windows.remove_quietly("windows.demo")
    assert windows.installed_apps() == {} and letter.read_text() == "keep me"
    assert not (home / "data/applications/stackforge-windows.demo.desktop").exists()


@pytest.mark.parametrize("bad", ["windows...", "windows./etc", "../x", "windows", "org.gimp.GIMP", "windows.a/../../b", "windows.a\n"])
def test_bad_names_never_become_folders(home, bad):
    with pytest.raises(FlatpakError):
        make(home).space(bad)


def test_a_changed_note_cannot_start_another_program(home):
    windows = make(home)
    windows.install_with_progress("windows.demo", lambda percent: None)
    note = windows.space("windows.demo") / "app.json"
    note.write_text(json.dumps({"name": "x", "program": "../../../../../bin/sh"}))
    with pytest.raises(FlatpakError, match="missing"):
        windows.run("windows.demo")


class Answer:
    def __init__(self, data, url):
        self.data, self.url, self.headers = [data, b""], url, {"Content-Length": str(len(data))}

    def __enter__(self):
        return self

    def __exit__(self, *error):
        return False

    def read(self, size):
        return self.data.pop(0)

    def geturl(self):
        return self.url


def test_only_the_checked_file_is_kept(tmp_path, monkeypatch):
    target, good = tmp_path / "a.exe", hashlib.sha256(b"right").hexdigest()

    def answer(data, url="https://cdn.example.org/a"):
        monkeypatch.setattr(backend.urllib.request, "urlopen", lambda *a, **o: Answer(data, url))
    answer(b"right")
    fetch("https://example.org/a", target, good.upper(), lambda part: None, lambda: False)
    assert target.read_bytes() == b"right"
    answer(b"wrong")
    with pytest.raises(FlatpakError, match="not the one we checked"):
        fetch("https://example.org/a", target, good, lambda part: None, lambda: False)
    assert not target.exists()
    answer(b"right", "http://example.org/a")
    with pytest.raises(FlatpakError, match="safe"):
        fetch("https://example.org/a", target, good, lambda part: None, lambda: False)
    with pytest.raises(FlatpakError, match="safe"):
        fetch("http://example.org/a", target, good, lambda part: None, lambda: False)


def test_broken_windows_files_never_crash(tmp_path):
    path = tmp_path / "x.exe"
    header = b"MZ" + bytes(58) + struct.pack("<I", 64)
    for data in (b"MZ", header, header + b"PE\0\0" + b"\xff" * 400, header + b"PE\0\0" + bytes(400), b"MZ" + b"\xff" * 5000):
        path.write_bytes(data)
        assert files.name(path) == "" and files.icon(path) is None
        path.with_suffix(".lnk").write_bytes(b"L\0\0\0" + data)
        files.shortcut(path.with_suffix(".lnk"))  # must not raise
