"""Installs and runs Windows apps, without the user ever meeting the engine.

The engine is Wine, taken from Flathub the first time a Windows app is
installed. Every app gets a space of its own: a folder that holds a small
Windows system and that one app. The app can use the internet, sound, the
screen and one folder in Documents. It cannot see any other personal file.
"""
import fcntl
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import threading
import urllib.parse
import urllib.request

from flatpak.backend import MISSING, Cancelled, Details, Flatpak, FlatpakError
from flatpak.permissions import Permission

from . import files

ENGINE, BRANCH = "org.winehq.Wine", "wow64-25.08"
ENGINE_REF = f"app/{ENGINE}/x86_64/{BRANCH}"
PREFIX = "windows."
APP_ID = re.compile(r"windows(\.[A-Za-z0-9_][A-Za-z0-9_-]*)+")
SHARED = "Windows apps"  # the folder in Documents that every Windows app may use
PERMISSIONS = [Permission("Internet"), Permission("Sound and microphone"),
               Permission(f"The folder \u201c{SHARED}\u201d in your Documents")]
SILENT = {
    "nsis": ["/S"],
    "inno": ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-"],
    "msi": ["/qn", "/norestart"],
    "exe": [],
}
# Waits for everything the app started, so that its settings are really saved.
SCRIPT = '"$@"; code=$?; wineserver -w; exit $code'
# Some silent installers end by opening a file window or the app itself, and
# would keep the Store waiting for ever. They get a moment to save, then close.
QUIET = '"$@"; code=$?; timeout 20 wineserver -w || wineserver -k; exit $code'
SETTINGS = """REGEDIT4

[HKEY_CURRENT_USER\\Software\\Wine\\WineDbg]
"ShowCrashDialog"=dword:00000000
"""
NOT_AN_APP = re.compile(r"uninst|unins\d|remove|readme|help|manual|licen[cs]e|website|homepage|update|crash|report", re.I)
FAILED = "The installer did not finish. This app may not work on Stack Forge OS."


def data_folder():
    return pathlib.Path(os.environ.get("XDG_DATA_HOME") or pathlib.Path.home() / ".local/share")


def documents():
    try:
        found = subprocess.run(["xdg-user-dir", "DOCUMENTS"], capture_output=True, text=True).stdout.strip()
    except OSError:
        found = ""
    # Without its own setting, xdg-user-dir answers with the whole home folder.
    return pathlib.Path(found) if found and pathlib.Path(found) != pathlib.Path.home() else pathlib.Path.home() / "Documents"


def fetch(url, target, sha256, progress, stopped):
    """Download over HTTPS and keep the file only if it is exactly the one we checked."""
    if not url.startswith("https://"):
        raise FlatpakError("This app has no safe download address.")
    digest, done = hashlib.sha256(), 0
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "stack-store"})
        with urllib.request.urlopen(request, timeout=30) as answer, open(target, "wb") as file:
            if not answer.geturl().startswith("https://"):
                raise FlatpakError("This app has no safe download address.")
            total = int(answer.headers.get("Content-Length") or 0)
            while block := answer.read(256 * 1024):
                if stopped():
                    raise Cancelled("Stopped.")
                file.write(block)
                digest.update(block)
                done += len(block)
                if total:
                    progress(min(1, done / total))
    except OSError as error:
        if getattr(error, "errno", None) == 28:
            raise FlatpakError("There is not enough free disk space.") from None
        raise FlatpakError("The app could not be downloaded. Check your internet connection and try again.") from None
    if digest.hexdigest().lower() != sha256.lower():
        target.unlink(missing_ok=True)
        raise FlatpakError("The downloaded file is not the one we checked, so it was not installed.")


class Job:
    """Looks like a process to the Store, so that Stop works at every step."""

    def __init__(self, popen):
        self._popen, self._child, self._stop = popen, None, threading.Event()

    def poll(self):
        return None

    def terminate(self):
        self._stop.set()
        child = self._child
        if child and child.poll() is None:
            child.terminate()

    def stopped(self):
        return self._stop.is_set()

    def follow(self, process):
        self._child = process
        if self.stopped():
            process.terminate()

    def run(self, command, **options):
        if self.stopped():
            raise Cancelled("Stopped.")
        self.follow(self._popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, **options))
        code = self._child.wait()
        if self.stopped():
            raise Cancelled("Stopped.")
        return code


class Windows:
    """Offers the Store the same actions as the Flatpak backend."""

    def __init__(self, apps=(), flatpak=None, folder=None, popen=subprocess.Popen, get=fetch, opener=None):
        self.apps = {app["id"]: app for app in apps if app["runtime"] == "wine"}
        self.flatpak = flatpak or Flatpak()
        # resolve(): on the installed OS, /home is a link to /var/home.
        self.folder = pathlib.Path(folder or data_folder() / "stackforge/windows").resolve()
        self.shared = (documents() / SHARED).resolve()
        self.menu = data_folder() / "applications"
        self.opener = opener or str(pathlib.Path(__file__).resolve().parents[2] / "stack-store/stack-store-open")
        self._popen, self._get = popen, get
        self._own = {}  # {id: path} of files the user chose

    # Where things are

    def space(self, app_id):
        if not APP_ID.fullmatch(app_id):
            raise FlatpakError("This is not a Windows app from the Store.")
        return self.folder / app_id

    def _note(self, app_id):
        try:
            note = json.loads((self.space(app_id) / "app.json").read_text(encoding="utf-8"))
            return note if isinstance(note, dict) and note.get("program") else None
        except (OSError, ValueError):
            return None

    # The engine

    def command(self, space, *arguments, program="wine", folder=None, script=SCRIPT):
        """A command that runs inside this app's space and can reach nothing else."""
        options = [
            "--sandbox", "--die-with-parent", f"--branch={BRANCH}", "--arch=x86_64",
            "--share=ipc", "--share=network", "--socket=x11", "--socket=wayland", "--socket=pulseaudio", "--device=dri",
            "--allow=multiarch", "--allow=devel",  # needed for 32-bit apps and by the engine itself
            f"--filesystem={space}", f"--filesystem={self.shared}",
            f"--env=WINEPREFIX={space / 'windows'}", "--env=WINEDEBUG=-all", "--env=WINEDLLOVERRIDES=winemenubuilder.exe=d",
        ]
        if folder:
            options.append(f"--cwd={folder}")
        return ["flatpak", "run", *options, "--command=sh", ENGINE, "-c", script, "sh", program, *map(str, arguments)]

    def engine_ready(self):
        refs = self.flatpak._read("list", "--app", "--columns=ref").split()
        return ENGINE_REF.removeprefix("app/") in refs or ENGINE_REF in refs

    def _install_engine(self, progress, job):
        self.flatpak._follow(["install", "--system", "-y", "flathub", ENGINE_REF], progress, job.follow)
        # The engine must not show up as an app of its own in the menu.
        self.menu.mkdir(parents=True, exist_ok=True)
        (self.menu / f"{ENGINE}.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=Windows support\nExec=true\nNoDisplay=true\nHidden=true\n", encoding="utf-8")

    def _prepare(self, space, job):
        """Give the app its own Windows system, copied from one that is made once."""
        if (space / "windows/system.reg").exists():
            return
        base = self.folder / "base"
        if not (base / "ready").exists():
            shutil.rmtree(base, ignore_errors=True)
            base.mkdir(parents=True)
            (base / "settings.reg").write_text(SETTINGS, encoding="ascii")
            # Without a display nothing about the engine appears on screen.
            quiet = {key: value for key, value in os.environ.items() if key not in ("DISPLAY", "WAYLAND_DISPLAY")}
            for step in (["wineboot", "-i"], ["regedit", "/S", "Z:" + str(base / "settings.reg").replace("/", "\\")]):
                if job.run(self.command(base, *step), env=quiet):
                    raise FlatpakError("Windows support could not be prepared on this computer.")
            (base / "ready").touch()
        # On Btrfs the copies share their space on disk.
        space.mkdir(parents=True, exist_ok=True)
        if job.run(["cp", "-a", "--reflink=auto", str(base / "windows"), str(space / "windows.part")]):
            raise FlatpakError("There is not enough free disk space.")
        (space / "windows.part").rename(space / "windows")
        for person in (space / "windows/drive_c/users").iterdir():
            theirs = person / "Documents"
            if person.name == "Public" or person.is_symlink() or not person.is_dir():
                continue
            if theirs.is_symlink():
                theirs.unlink()
            else:
                shutil.rmtree(theirs, ignore_errors=True)
            theirs.symlink_to(self.shared)

    # What the Store asks for

    def choose(self, path):
        """Get ready to install a file the user opened. Returns {id, name}."""
        path = pathlib.Path(path)
        try:
            kind = files.kind(path)
            if kind is None:
                raise FlatpakError("This is not a Windows app. Choose a file that ends in .exe or .msi.")
            with open(path, "rb") as file:
                digest = hashlib.file_digest(file, "sha256").hexdigest()
        except OSError:
            raise FlatpakError("This file could not be read.") from None
        stem = re.sub(r"[-_. ]*(setup|install(er)?|x64|x86|win(32|64)?)\b", "", path.stem, flags=re.I).strip(" -_.") or path.stem
        name = re.sub(r"\s*(setup|installer)$", "", files.name(path), flags=re.I) or stem
        name = "".join(char for char in name if char.isprintable())[:60] or "Windows app"
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:30] or "app"
        app_id = f"windows.file.{slug}-{digest[:8]}"
        self._own[app_id] = path
        return {"id": app_id, "name": name, "size": path.stat().st_size}

    def details(self, app_id):
        app, download = self.apps.get(app_id), 0
        if app:
            download = self._remote_size(app["sources"]["exeUrl"])
        elif app_id not in self._own and not self._note(app_id):
            raise FlatpakError("Choose the file again.")
        shared = 0
        if not self.engine_ready():
            shared = self.flatpak.details(f"{ENGINE}//{BRANCH}")
            shared = shared.download + (shared.shared_download or 0) if shared.download is not None else None
        return Details(list(PERMISSIONS), download, shared)

    @staticmethod
    def _remote_size(url):
        try:
            request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "stack-store"})
            with urllib.request.urlopen(request, timeout=15) as answer:
                return int(answer.headers["Content-Length"])
        except (OSError, ValueError, TypeError):
            return None

    def installed_apps(self):
        found = {}
        for path in sorted(self.folder.glob(PREFIX + "*/app.json")):
            note = self._note(path.parent.name) if APP_ID.fullmatch(path.parent.name) else None
            if note:
                found[path.parent.name] = (str(note.get("name") or path.parent.name), str(note.get("summary") or "Windows app"))
        return found

    def updates(self):
        """{id: 0} for our own picks that have a newer version."""
        notes = {app_id: self._note(app_id) for app_id in self.apps}
        return {app_id: 0 for app_id, note in notes.items() if note and note.get("version") != self.apps[app_id]["version"]}

    def install_with_progress(self, app_id, progress, started=lambda process: None):
        job, app, own = Job(self._popen), self.apps.get(app_id), self._own.get(app_id)
        started(job)
        if not app and not own:
            raise FlatpakError("Choose the file again.")
        space = self.space(app_id)
        fresh = not self._note(app_id)
        try:
            self._install(app_id, app, own, space, progress, job)
        except BaseException:
            if fresh:  # never leave half an app behind
                self._delete(app_id)
            raise

    update_with_progress = install_with_progress

    def _install(self, app_id, app, own, space, progress, job):
        begin = 2
        if not self.engine_ready():
            self._install_engine(lambda percent: progress(round(percent * 0.6)), job)
            begin = 60
        progress(begin)
        space.mkdir(parents=True, exist_ok=True)
        self.shared.mkdir(parents=True, exist_ok=True)
        self._prepare(space, job)
        progress(begin + (85 - begin) // 3)
        half = begin + (85 - begin) // 3
        name = app["name"] if app else self.choose(own)["name"]
        inside = space / "windows/drive_c"
        if own and not files.installs(own):  # the file is the app itself
            home = inside / "Apps"
            home.mkdir(exist_ok=True)
            program = home / own.name
            shutil.copyfile(own, program)
            found = (program, "")
        else:
            ending = ".msi" if (own and files.kind(own) == "msi") or (app and app["sources"]["installer"] == "msi") else ".exe"
            setup = space / f"setup{ending}"
            if app:
                self._get(app["sources"]["exeUrl"], setup, app["sources"]["sha256"],
                          lambda part: progress(round(half + part * (85 - half))), job.stopped)
                switches = SILENT[app["sources"]["installer"]] + app["sources"].get("switches", [])
            else:
                shutil.copyfile(own, setup)
                switches = []
            progress(88)
            before = self._programs(inside)
            run = ["msiexec", "/i", setup] if ending == ".msi" else [setup]
            code = job.run(self.command(space, *run, *switches, script=QUIET if app else SCRIPT))
            setup.unlink(missing_ok=True)
            old = self._note(app_id)
            if old and (space / old["program"]).is_file() and not (app and app["sources"].get("program")):
                found = (space / old["program"], old.get("arguments", ""))
            else:
                found = self._find(inside, before, app)
            if not found:
                raise FlatpakError(FAILED if app or code else "The installer was closed before it finished.")
        progress(97)
        self._write(app_id, app, name, space, *found)

    # What an installer left behind

    @staticmethod
    def _programs(inside):
        return {path for path in inside.rglob("*") if path.suffix.lower() == ".exe" and path.is_file()
                and "windows" != path.relative_to(inside).parts[0].lower()}

    @staticmethod
    def _real(inside, windows_path):
        """C:\\Program Files\\x.exe -> the file on this computer, whatever its letter case."""
        parts = windows_path.replace("/", "\\").split("\\")
        if parts[0].lower() != "c:" or ".." in parts:
            return None
        here = inside
        for part in filter(None, parts[1:]):
            exact = here / part
            if not exact.exists():
                exact = next((entry for entry in (here.iterdir() if here.is_dir() else ())
                              if entry.name.lower() == part.lower()), None)
                if exact is None:
                    return None
            here = exact
        return here if here.is_file() else None

    def _find(self, inside, before, app):
        """(program, arguments): the one we know, else a new shortcut, else the largest new program."""
        if app and app["sources"].get("program"):
            known = self._real(inside, app["sources"]["program"])
            if known:
                return known, ""
        links = [path for path in inside.rglob("*") if path.suffix.lower() == ".lnk" and not NOT_AN_APP.search(path.stem)]
        for link in sorted(links, key=lambda path: (len(path.parts), path.name)):
            target = files.shortcut(link)
            program = target and self._real(inside, target[0])
            if program and program.suffix.lower() == ".exe" and program not in before:
                return program, target[1]
        new = [path for path in self._programs(inside) - before if not NOT_AN_APP.search(path.stem)]
        return (max(new, key=lambda path: path.stat().st_size), "") if new else None

    def _write(self, app_id, app, name, space, program, arguments):
        picture = files.icon(program)
        for old in space.glob("icon.*"):
            old.unlink()
        if picture:
            (space / f"icon.{picture[0]}").write_bytes(picture[1])
        note = {"name": name, "summary": app["summary"] if app else "Windows app from your own file",
                "version": app["version"] if app else "", "program": str(program.relative_to(space)), "arguments": arguments}
        part = space / "app.json.part"
        part.write_text(json.dumps(note, indent=2) + "\n", encoding="utf-8")
        part.rename(space / "app.json")
        self.menu.mkdir(parents=True, exist_ok=True)
        quoted = self.opener.replace("\\", "\\\\").replace('"', '\\"').replace("`", "\\`").replace("$", "\\$").replace("%", "%%")
        entry = ["[Desktop Entry]", "Type=Application", "Name=" + name.replace("\\", "\\\\"), "Comment=Windows app",
                 f'Exec="{quoted}" {app_id}', "Terminal=false", "Categories=Utility;",
                 f"StartupWMClass={program.name.lower()}"]
        icon = self.icon(app_id)
        if icon:
            entry.append(f"Icon={icon}")
        (self.menu / f"stackforge-{app_id}.desktop").write_text("\n".join(entry) + "\n", encoding="utf-8")

    def icon(self, app_id):
        return next(iter(sorted(self.space(app_id).glob("icon.*"))), None)

    def _delete(self, app_id):
        shutil.rmtree(self.space(app_id), ignore_errors=True)
        (self.menu / f"stackforge-{app_id}.desktop").unlink(missing_ok=True)

    def remove_quietly(self, app_id):
        with self._lock(app_id):
            self._delete(app_id)

    # Running

    def _lock(self, app_id):
        """Two copies of one app would damage each other's settings."""
        self.folder.mkdir(parents=True, exist_ok=True)
        file = open(self.folder / f"{app_id}.lock", "w")
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            file.close()
            note = self._note(app_id) or {}
            raise FlatpakError(f"{note.get('name', 'This app')} is open. Close it first.") from None
        return file

    def start(self, app_id):
        if not self._note(app_id):
            raise FlatpakError("This app is not installed.")
        self._lock(app_id).close()  # say so here if it is already open
        self._popen([self.opener, app_id], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL, start_new_session=True)

    def run(self, app_id):
        """Run an app and wait until it is closed. Used by stack-store-open."""
        note, space = self._note(app_id), self.space(app_id)
        if not note:
            raise FlatpakError("This app is not installed.")
        program = (space / str(note["program"])).resolve()
        if not program.is_relative_to(space.resolve()) or not program.is_file():
            raise FlatpakError("A part of this app is missing. Remove it and install it again.")
        if not self.engine_ready():
            raise FlatpakError("Windows support is missing. Install the app again from the Stack Store.")
        self.shared.mkdir(parents=True, exist_ok=True)
        with self._lock(app_id):
            arguments = shlex.split(str(note.get("arguments", "")), posix=False)
            try:
                return self._popen(self.command(space, program, *arguments, folder=program.parent)).wait()
            except FileNotFoundError:
                raise FlatpakError(MISSING) from None
