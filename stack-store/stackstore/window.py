"""The Stack Store window. The screens are in ui/, this file gives them data.

Everything slow runs in the background so that the window never freezes.
"""
import json
import os
import pathlib
import signal
import sys
from concurrent.futures import ThreadPoolExecutor

from PyQt6.QtCore import QObject, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QFontDatabase, QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine

from . import catalog, cli, library  # cli also makes runtime-manager importable
from .online import Online

from wine.backend import ENGINE, PREFIX, Windows  # noqa: E402

UI = catalog.ROOT / "ui"
LEVELS = {"verified": 4, "supported": 3, "community-tested": 2, "experimental": 1, "unsupported": 0}


def settings_file():
    base = os.environ.get("XDG_CONFIG_HOME") or pathlib.Path.home() / ".config"
    return pathlib.Path(base) / "stackforge" / "store.json"


class Bridge(QObject):
    """What the screens can see and do."""
    installedChanged = pyqtSignal()
    jobChanged = pyqtSignal()
    updatesChanged = pyqtSignal()
    detailsChanged = pyqtSignal()
    aboutChanged = pyqtSignal()
    listsChanged = pyqtSignal()
    iconReady = pyqtSignal(str, str)  # app id, file address
    limitedChanged = pyqtSignal()
    fileReady = pyqtSignal(str)  # app id of a file the user opened
    message = pyqtSignal(str, bool)  # text, is it a problem
    _done = pyqtSignal(object)  # carries work back to the window's own thread

    def __init__(self, store=None, online=None, settings=None, books=None, windows=None):
        super().__init__()
        self.store = store or cli.Store()
        self.flatpak = self.store.flatpak
        self.windows = windows or Windows(self.store.apps, self.flatpak)
        self.online = online or Online()
        self.library = books or library.Library(self.online, self.store.arch)
        self.settings = pathlib.Path(settings or settings_file())
        # Our picks. Only apps this version can really install are shown.
        self.apps = {app["id"]: self._describe(app) for app in self.store.apps
                     if app["runtime"] in ("flatpak", "wine")}
        self._picks = list(self.apps)
        # Flathub's apps join self.apps when a screen asks for them.
        self._lists, self._pages, self._addresses = {}, {}, {}
        shown = json.loads((catalog.ROOT / "collections.json").read_text(encoding="utf-8"))
        self._collections = {name: [i for i in ids if i in self.apps] for name, ids in shown.items()}
        swaps = json.loads((catalog.ROOT / "alternatives.json").read_text(encoding="utf-8"))
        self._alternatives = [swap for swap in swaps if swap["app"] in self.apps]
        self._installed, self._updates, self._details, self._about = [], {}, {}, {}
        self._icons, self._wanted, self._queue, self._job = {}, set(), [], {}
        self._checked = self._checking = self._ready = False
        self._process = None
        self._limited = self._load_limited()
        self._readers = ThreadPoolExecutor(4)
        self._painters = ThreadPoolExecutor(4)  # icons, apart so that they never delay text
        self._worker = ThreadPoolExecutor(1)  # Flatpak changes run one at a time
        self._done.connect(lambda call: call())

    def _backend(self, app_id):
        """Windows apps and Flatpak apps offer the same actions."""
        return self.windows if app_id.startswith(PREFIX) else self.flatpak

    def _describe(self, app):
        label = self.store.label(app)
        return {"id": app["id"], "name": app["name"], "summary": app["summary"], "category": app["category"],
                "developer": app["developer"], "kind": cli.TYPES[app["type"]], "level": LEVELS[label],
                "label": cli.LABELS[label], "experimental": label == "experimental", "untested": False, "trust": ""}

    def _remember(self, apps):
        """Add apps from Flathub or this computer. Our own descriptions stay as they are."""
        for app in apps:
            if app["id"] in self._picks or app["id"] == ENGINE:
                continue
            trust = ""
            if "verified" in app:
                trust = ("Publisher confirmed by Flathub" if app["verified"] else "Publisher not confirmed by Flathub") \
                    + (". Open source." if app["free"] else ". Not open source.")
            elif app["id"] in self.apps:
                continue  # Flathub told us more than this computer can
            self.apps[app["id"]] = {
                "id": app["id"], "name": app["name"], "summary": app["summary"], "category": app.get("category", ""),
                "developer": app.get("developer") or "Unknown", "level": 0,
                "kind": cli.TYPES["windows-app" if app["id"].startswith(PREFIX) else "linux-app"],
                "label": "Not tested yet", "experimental": False, "untested": True, "trust": trust}
            self._addresses[app["id"]] = app.get("icon", "")

    def _run(self, work, then, pool=None):
        """Do work in the background, then call then(result, error) here."""
        def task():
            result = error = None
            try:
                result = work()
            except (cli.FlatpakError, catalog.CatalogError) as problem:
                error = str(problem)
            except Exception as problem:  # never leave a screen waiting for ever
                print(f"stack-store: {problem!r}", file=sys.stderr)
                error = "Something went wrong. Please try again."
            self._done.emit(lambda: then(result, error))
        (pool or self._readers).submit(task)

    # Settings

    def _load_limited(self):
        try:
            return bool(json.loads(self.settings.read_text(encoding="utf-8"))["limitedInternet"])
        except (OSError, ValueError, KeyError, TypeError):
            return True

    @pyqtProperty(bool, notify=limitedChanged)
    def limited(self):
        return self._limited

    @limited.setter
    def limited(self, value):
        if value == self._limited:
            return
        self._limited = value
        self.limitedChanged.emit()
        try:
            self.settings.parent.mkdir(parents=True, exist_ok=True)
            self.settings.write_text(json.dumps({"limitedInternet": value}) + "\n", encoding="utf-8")
        except OSError:
            self.message.emit("This setting could not be saved.", True)

    # Data for the screens

    @pyqtSlot(str, result="QVariantMap")
    def app(self, app_id):
        return self.apps.get(app_id, {})

    @pyqtProperty("QStringList", constant=True)
    def categories(self):
        return list(library.CATEGORIES)

    @pyqtSlot(str, result="QStringList")
    def picks(self, category):
        """Our own chosen apps, in one category or all of them."""
        return [app_id for app_id in self._picks if not app_id.startswith(PREFIX)
                and (not category or self.apps[app_id]["category"] == category)]

    @pyqtProperty("QStringList", constant=True)
    def windowsApps(self):
        return [app_id for app_id in self._picks if app_id.startswith(PREFIX)]

    @pyqtProperty("QVariantMap", constant=True)
    def collections(self):
        return self._collections

    @pyqtProperty("QVariantList", constant=True)
    def alternatives(self):
        """Linux apps that replace a Windows app: {windows, app, why}."""
        return self._alternatives

    @pyqtProperty(bool, notify=installedChanged)
    def ready(self):
        return self._ready

    @pyqtProperty("QStringList", notify=installedChanged)
    def installed(self):
        return self._installed

    @pyqtProperty("QVariantMap", notify=updatesChanged)
    def updates(self):
        return self._updates

    @pyqtProperty(bool, notify=updatesChanged)
    def checkedUpdates(self):
        return self._checked

    @pyqtProperty(bool, notify=updatesChanged)
    def checkingUpdates(self):
        return self._checking

    @pyqtProperty("QVariantMap", notify=jobChanged)
    def job(self):
        """What Flatpak is doing now: {action, id, percent}, or empty."""
        return self._job

    @pyqtProperty("QStringList", notify=jobChanged)
    def waiting(self):
        return [app_id for _, app_id in self._queue]

    @pyqtProperty("QVariantMap", notify=detailsChanged)
    def details(self):
        return self._details

    @pyqtProperty("QVariantMap", notify=aboutChanged)
    def about(self):
        return self._about

    @pyqtSlot(str, result="QStringList")
    def search(self, words):
        """Matches among our own picks. Flathub's come from openList("search:words")."""
        found = {app["id"] for app in catalog.search(self.store.apps, words)}
        return [app_id for app_id in self._picks if app_id in found]

    # Flathub's library. A list is named "category:Games" or "search:chess".

    @pyqtProperty("QVariantMap", notify=listsChanged)
    def lists(self):
        """{name: {state: loading, ready or failed, pages, more, total, error}}"""
        return self._lists

    @pyqtSlot(str, int, result="QStringList")
    def page(self, name, number):
        pages = self._pages.get(name, [])
        return pages[number] if 0 <= number < len(pages) else []

    @pyqtSlot(str)
    def openList(self, name):
        if name not in self._lists:
            self.moreOf(name)

    @pyqtSlot(str)
    def moreOf(self, name):
        """Load the next page of a list, or try a failed one again."""
        kind, _, words = name.partition(":")
        known = self._lists.get(name, {})
        if known.get("state") == "loading" or (known.get("state") == "ready" and not known["more"]):
            return
        if kind == "category" and words not in library.CATEGORIES or not words.strip():
            return
        pages = self._pages.setdefault(name, [])
        number = len(pages) + 1
        age = library.DAY * (7 if self._limited else 1)

        def show(**values):
            self._lists = {**self._lists, name: {"pages": len(pages), "more": False, "total": 0, "error": "",
                                                 **known, **values}}
            self.listsChanged.emit()

        def then(result, error):
            if error:
                show(state="failed", error=error)
                return
            self._remember(result["apps"])
            seen = {app_id for page in pages for app_id in page}
            seen |= set(self.search(words) if kind == "search" else self.picks(words))
            pages.append([app["id"] for app in result["apps"] if app["id"] not in seen | {ENGINE}])
            show(state="ready", pages=len(pages), more=result["more"], total=result["total"], error="")
        show(state="loading", error="")
        ask = self.library.search if kind == "search" else self.library.category
        self._run(lambda: ask(words, number, age), then)

    # Loading

    @pyqtSlot()
    def start(self):
        self.refresh()
        if not self._limited:
            self.checkUpdates()

    @pyqtSlot(str, result=str)
    def icon(self, app_id):
        """The icon if it is here. Otherwise fetch it, and tell with iconReady."""
        if app_id in self._icons:
            return self._icons[app_id]
        if app_id in self.apps and app_id not in self._wanted:
            self._wanted.add(app_id)
            address = self._addresses.get(app_id, "")

            def then(result, error):
                self._wanted.discard(app_id)
                if result:
                    self._icons[app_id] = QUrl.fromLocalFile(str(result)).toString()
                    self.iconReady.emit(app_id, self._icons[app_id])
            if app_id.startswith(PREFIX):  # from the installed app itself
                self._run(lambda: self.windows.icon(app_id), then, self._painters)
            else:
                self._run(lambda: self.online.icon(app_id, address), then, self._painters)
        return ""

    @pyqtSlot()
    def refresh(self):
        def then(result, error):
            if error:
                self.message.emit(error, True)
            self._ready = True
            found = result or {}
            self._remember({"id": key, "name": name, "summary": summary} for key, (name, summary) in found.items())
            self._set_installed(found)
        self._run(lambda: {**self.flatpak.installed_apps(), **self.windows.installed_apps()}, then)

    def _set_installed(self, ids):
        self._installed = sorted((key for key in ids if key in self.apps), key=lambda key: self.apps[key]["name"].lower())
        self.installedChanged.emit()

    @pyqtSlot(str)
    def loadDetails(self, app_id):
        """Read what the app can use. Nothing can be installed before this."""
        if app_id not in self.apps or self._details.get(app_id, {}).get("state") in ("loading", "ready"):
            return

        def show(**values):
            self._details = {**self._details, app_id: values}
            self.detailsChanged.emit()

        def then(result, error):
            if error:
                show(state="failed", error=error)
                return
            show(state="ready", missing=cli.not_requested(result.permissions),
                 permissions=[{"text": p.text, "sensitive": p.sensitive} for p in result.permissions],
                 download=result.download if result.download is not None else -1,
                 shared=result.shared_download if result.shared_download is not None else -1)
        show(state="loading")
        self._run(lambda: self._backend(app_id).details(app_id), then)

    @pyqtSlot(str, bool)
    def loadAbout(self, app_id, pictures):
        def then(result, error):
            text, paths = result or (None, [])
            self._about = {**self._about, app_id: {
                "text": (text or {}).get("text", ""), "loaded": True, "asked": pictures,
                "available": len((text or {}).get("pictures", [])),
                "pictures": [QUrl.fromLocalFile(str(path)).toString() for path in paths]}}
            self.aboutChanged.emit()
        if app_id.startswith(PREFIX):
            then(None, None)
        else:
            self._run(lambda: (self.online.about(app_id), self.online.pictures(app_id) if pictures else []), then)

    @pyqtSlot(QUrl)
    def openFile(self, address):
        """The user chose or double-clicked a Windows file. Ask before anything runs."""
        def then(result, error):
            if error:
                self.message.emit(error, True)
                return
            self._remember([{**result, "summary": "Windows app from your own file"}])
            self.fileReady.emit(result["id"])
        path = address.toLocalFile()
        self._run(lambda: self.windows.choose(path), then)

    @pyqtSlot()
    def checkUpdates(self):
        if self._checking:
            return

        def then(result, error):
            self._checking = False
            if error:
                self.message.emit(error, True)
            else:
                self._updates, self._checked = result, True
            self.updatesChanged.emit()
        self._checking = True
        self.updatesChanged.emit()
        self._run(lambda: {**self.flatpak.updates(), **self.windows.updates()}, then)

    # Changes

    @pyqtSlot(str)
    def install(self, app_id):
        if self._details.get(app_id, {}).get("state") != "ready":
            self.message.emit("The Store could not read what this app can use, so it was not installed.", True)
            return
        self._add("install", app_id)

    @pyqtSlot(str)
    def remove(self, app_id):
        self._add("remove", app_id)

    @pyqtSlot(str)
    def update(self, app_id):
        """Update one app, or everything when the name is empty."""
        self._add("update", app_id)
        if not app_id:
            for key in self._updates:
                if key.startswith(PREFIX):
                    self._add("update", key)

    @pyqtSlot(str)
    def open(self, app_id):
        if app_id in self._installed:
            self._run(lambda: self._backend(app_id).start(app_id),
                      lambda result, error: error and self.message.emit(error, True))

    @pyqtSlot(str)
    def stop(self, app_id):
        """Stop the running job, or take a waiting one out of the queue."""
        if self._job.get("id") == app_id:
            if self._process and self._process.poll() is None:
                self._process.terminate()
        else:
            self._queue = [entry for entry in self._queue if entry[1] != app_id]
            self.jobChanged.emit()

    def _add(self, action, app_id):
        known = app_id in self.apps or (action == "update" and not app_id)
        if not known or app_id == self._job.get("id") or (action, app_id) in self._queue:
            return
        self._queue.append((action, app_id))
        self.jobChanged.emit()
        self._next()

    def _next(self):
        if self._job or not self._queue:
            return
        action, app_id = self._queue.pop(0)
        self._job = {"action": action, "id": app_id, "percent": 0}
        self._process = None
        self.jobChanged.emit()

        def progress(percent):
            def show():
                self._job = {**self._job, "percent": percent}
                self.jobChanged.emit()
            self._done.emit(show)

        def started(process):
            self._process = process

        def work():
            if action == "install":
                self._backend(app_id).install_with_progress(app_id, progress, started)
            elif action == "update":
                self._backend(app_id).update_with_progress(app_id or None, progress, started)
            else:
                self._backend(app_id).remove_quietly(app_id)
        self._run(work, lambda result, error: self._finished(action, app_id, error), self._worker)

    def _finished(self, action, app_id, error):
        name = self.apps[app_id]["name"] if app_id else "Everything"
        done = {"install": "is installed", "update": "is up to date", "remove": "is removed. Its settings were kept"}
        if app_id.startswith(PREFIX):
            done["remove"] = "is removed"
            self._icons.pop(app_id, None)
        if error:
            self.message.emit(error if error == "Stopped." else f"{name}: {error}" if app_id else error,
                              error != "Stopped.")
        else:
            self.message.emit(f"{name} {done[action]}.", False)
            if action == "update" and not app_id:
                self._updates = {}
            elif action != "install":
                self._updates = {key: value for key, value in self._updates.items() if key != app_id}
            if action == "install":  # shared parts are here now: sizes changed
                self._details = {key: value for key, value in self._details.items() if key == app_id}
                self.detailsChanged.emit()
            if action == "install" or action == "remove":
                wanted = set(self._installed) | {app_id} if action == "install" else set(self._installed) - {app_id}
                self._set_installed(wanted)
            if app_id.startswith(PREFIX):
                self.icon(app_id)  # iconReady tells the screens when it is read
            self.updatesChanged.emit()
        self._job = {}
        self._process = None
        self.jobChanged.emit()
        self.refresh()
        self._next()

    @pyqtSlot()
    def shutDown(self):
        self._queue.clear()
        if self._process and self._process.poll() is None:
            self._process.terminate()
        self._readers.shutdown(wait=False, cancel_futures=True)
        self._painters.shutdown(wait=False, cancel_futures=True)
        self._worker.shutdown(wait=False, cancel_futures=True)


def create(bridge):
    """Load the screens. Returns the engine, which must be kept alive."""
    for font in sorted((UI / "fonts").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(font))
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"store": bridge})
    engine.load(QUrl.fromLocalFile(str(UI / "Main.qml")))
    if not engine.rootObjects():
        raise RuntimeError("the window could not be opened")
    return engine


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QGuiApplication(sys.argv)
    app.setApplicationName("stack-store")
    app.setApplicationDisplayName("Stack Store")
    app.setDesktopFileName("org.stackforge.Store")
    app.setWindowIcon(QIcon(str(UI / "art" / "logo.svg")))
    bridge = Bridge()
    engine = create(bridge)
    if "--check" in sys.argv:  # used while building the OS image
        print(f"The Store window loads, with {len(bridge.apps)} apps.")
        sys.stdout.flush()
        os._exit(0)
    bridge.start()
    if len(sys.argv) == 2:
        bridge.openFile(QUrl.fromLocalFile(os.path.abspath(sys.argv[1])))
    app.aboutToQuit.connect(bridge.shutDown)
    code = app.exec()
    del engine  # before the bridge it uses
    os._exit(code)  # do not wait for downloads that nobody needs any more
