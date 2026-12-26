"""Runs Flatpak for the Stack Store. Commands are lists, never shell text."""
import os
import re
import subprocess
from dataclasses import dataclass

from . import permissions

REMOTE = "flathub"
MISSING = "Flatpak is not installed. On Ubuntu run: sudo apt install flatpak"
# C.UTF-8 keeps messages in English so explain() can recognise them.
ENVIRONMENT = {**os.environ, "LC_ALL": "C.UTF-8"}
SETUP = "flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo"


class FlatpakError(Exception):
    """A problem worth showing to the user in plain words."""


class Cancelled(FlatpakError):
    """The user stopped an install or update."""


@dataclass(frozen=True)
class Details:
    """What the Store shows before an install. Sizes are in bytes, None if unknown."""
    permissions: list
    download: int | None
    shared_download: int | None  # shared parts still missing here; 0 if none


UNITS = {"byte": 1, "bytes": 1, "kB": 10**3, "MB": 10**6, "GB": 10**9}


def size(text):
    """'1.5 MB' -> 1500000. Flatpak puts a non-breaking space before the unit."""
    match = re.search(r"([\d.,]+)\s*(bytes?|kB|MB|GB)", text or "")
    return round(float(match[1].replace(",", ".")) * UNITS[match[2]]) if match else None


def percent(line):
    """Overall progress from a line such as 'Installing 2/4…  50%  1.2 MB/s'."""
    match = re.search(r"(?:(\d+)/(\d+))?\D*?(\d{1,3})%", line)
    if not match:
        return None
    step, steps = int(match[1] or 1), int(match[2] or 1)
    return min(100, round((step - 1 + int(match[3]) / 100) / steps * 100))


def explain(message):
    """Turn Flatpak's error text into something a person can act on."""
    text = message.strip()
    low = text.lower()
    if "no remote" in low or "remote \"flathub\" not found" in low:
        return f"Flathub is not set up on this computer. Run:\n  {SETUP}"
    if "resolve" in low or "connect" in low or "timed out" in low or "network" in low \
            or "unable to load summary" in low:
        return "Flathub could not be reached. Check your internet connection and try again."
    if "no such ref" in low or "not found in remote" in low or "nothing matches" in low or "can't find ref" in low:
        return "Flathub does not offer this app, or not under this name."
    if "not allowed for user" in low or "not authorized" in low:
        return "This change needs the password of an administrator of this computer."
    if "no space left" in low or "not enough disk space" in low:
        return "There is not enough free disk space."
    return text.splitlines()[-1] if text else "Flatpak failed without giving a reason."


class Flatpak:
    def __init__(self, run=subprocess.run, popen=subprocess.Popen):
        self._run, self._popen = run, popen

    def _read(self, *args):
        try:
            result = self._run(["flatpak", *args], capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, env=ENVIRONMENT)
        except FileNotFoundError:
            raise FlatpakError(MISSING) from None
        if result.returncode != 0:
            raise FlatpakError(explain(result.stderr or result.stdout))
        return result.stdout

    def _show(self, *args):
        """Run with Flatpak's own progress display."""
        try:
            result = self._run(["flatpak", *args])
        except FileNotFoundError:
            raise FlatpakError(MISSING) from None
        if result.returncode != 0:
            raise FlatpakError("Flatpak did not finish. The reason is shown above.")

    def _follow(self, args, progress, started):
        """Run without a terminal, reporting overall progress from 0 to 100."""
        try:
            process = self._popen(["flatpak", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                                  env=ENVIRONMENT)
        except FileNotFoundError:
            raise FlatpakError(MISSING) from None
        started(process)
        output, highest = [], 0
        with process:
            for line in process.stdout:
                done = percent(line)
                if done is None:
                    output = [*output[-20:], line]
                elif done > highest:
                    highest = done
                    progress(done)
        if process.returncode < 0:
            raise Cancelled("Stopped.")
        if process.returncode:
            errors = [line for line in output if line.lower().startswith("error")]
            raise FlatpakError(explain("".join(errors or output)))

    def installed(self):
        output = self._read("list", "--app", "--columns=application")
        return {line.strip() for line in output.splitlines() if "." in line}

    def installed_apps(self):
        """{id: (name, summary)} of every installed app, also those not from our Store."""
        rows = (line.split("\t") for line in
                self._read("list", "--app", "--columns=application,name,description").splitlines())
        return {row[0].strip(): (row[1].strip() or row[0].strip(), row[2].strip())
                for row in rows if len(row) == 3 and "." in row[0]}

    def exists(self, app_id):
        self._read("remote-info", "--system", "--show-ref", REMOTE, app_id)
        return True

    def permissions(self, app_id):
        text = self._read("remote-info", "--system", "--show-metadata", REMOTE, app_id)
        return permissions.describe(text)

    def details(self, app_id):
        """Permissions and download size. Only the permissions are required."""
        text = self._read("remote-info", "--system", "--show-metadata", REMOTE, app_id)
        download = shared = None
        try:
            download = self._download_size(app_id)
            runtime = re.search(r"^runtime=(\S+)$", text, re.M)
            if runtime:
                present = self._read("list", "--system", "--runtime", "--columns=ref").split()
                shared = 0 if runtime[1] in present else self._download_size("runtime/" + runtime[1])
        except FlatpakError:
            pass
        return Details(permissions.describe(text), download, shared)

    def _download_size(self, ref):
        match = re.search(r"^\s*Download:(.*)$", self._read("remote-info", "--system", REMOTE, ref), re.M)
        return size(match[1]) if match else None

    def updates(self):
        """{name: bytes to download} for every app and shared part with an update."""
        output = self._read("remote-ls", "--system", "--updates", "--columns=application,download-size", REMOTE)
        rows = (line.split("\t") for line in output.splitlines())
        return {row[0].strip(): size(row[-1]) or 0 for row in rows if "." in row[0]}

    def install_with_progress(self, app_id, progress, started=lambda process: None):
        self._follow(["install", "--system", "--app", "-y", REMOTE, app_id], progress, started)

    def update_with_progress(self, app_id, progress, started=lambda process: None):
        """Update one app, or everything when app_id is None."""
        self._follow(["update", "--system", "-y", *([app_id] if app_id else [])], progress, started)

    def remove_quietly(self, app_id):
        self._read("uninstall", "--system", "--app", "-y", app_id)

    def start(self, app_id):
        """Open an app without waiting for it to close."""
        try:
            self._popen(["flatpak", "run", app_id], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        stdin=subprocess.DEVNULL, start_new_session=True)
        except FileNotFoundError:
            raise FlatpakError(MISSING) from None

    def install(self, app_id):
        self._show("install", "--system", "--app", "-y", REMOTE, app_id)

    def remove(self, app_id, delete_data=False):
        self._show("uninstall", "--app", "-y", *(["--delete-data"] if delete_data else []), app_id)

    def open(self, app_id):
        self._show("run", app_id)
