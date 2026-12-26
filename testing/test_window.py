"""Stack Store window tests. They need PyQt6 and are skipped without it.

Flatpak and the internet are replaced: nothing is installed or downloaded.
"""
import json
import os
import pathlib
import sys
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
pytest.importorskip("PyQt6.QtQuick", exc_type=ImportError)
from PyQt6.QtCore import QObject, qInstallMessageHandler
from PyQt6.QtGui import QGuiApplication

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "stack-store"), str(ROOT / "runtime-manager")]
from flatpak.backend import Cancelled, Details, FlatpakError
from flatpak.permissions import Permission
from stackstore import catalog, cli, library, window
from wine.backend import ENGINE, Windows
from stackstore.online import Online, allowed, plain

GIMP = "org.gimp.GIMP"


class FakeFlatpak:
    def __init__(self):
        self.apps, self.calls, self.offline, self.hold, self.stopped = set(), [], False, False, False

    def installed_apps(self):
        return {app_id: (app_id.split(".")[-1], "") for app_id in self.apps}

    def details(self, app_id):
        if self.offline:
            raise FlatpakError("Flathub could not be reached.")
        return Details([Permission("All your files", True), Permission("Internet")], 20_000_000, 5_000_000)

    def updates(self):
        return {app_id: 1000 for app_id in self.apps}

    def install_with_progress(self, app_id, progress, started):
        self.calls.append(app_id)
        started(self)
        progress(40)
        while self.hold and not self.stopped:
            time.sleep(0.01)
        if self.stopped:
            raise Cancelled("Stopped.")
        self.apps.add(app_id)

    def update_with_progress(self, app_id, progress, started):
        self.calls.append(("update", app_id))

    def remove_quietly(self, app_id):
        self.apps.discard(app_id)

    # stands in for the running process
    def poll(self):
        return None

    def terminate(self):
        self.stopped = True


@pytest.fixture(scope="module")
def app():
    return QGuiApplication.instance() or QGuiApplication([])


@pytest.fixture
def bridge(app, tmp_path):
    def offline(url, body=None):
        raise OSError("no internet")
    flatpak = FakeFlatpak()
    made = window.Bridge(cli.Store(flatpak, arch="x86_64"), Online(tmp_path / "cache", offline), tmp_path / "s.json",
                         windows=Windows(cli.Store(flatpak).apps, flatpak, tmp_path / "windows"))
    made.fake, made.said = flatpak, []
    made.message.connect(lambda text, problem: made.said.append((text, problem)))
    yield made
    made.shutDown()


def until(app, condition):
    end = time.time() + 10
    while not condition():
        assert time.time() < end, "waited too long"
        app.processEvents()
        time.sleep(0.005)


def ready(app, bridge, app_id=GIMP):
    bridge.loadDetails(app_id)
    until(app, lambda: bridge.details.get(app_id, {}).get("state") == "ready")


def test_install_and_remove(app, bridge):
    ready(app, bridge)
    assert bridge.details[GIMP]["permissions"][0] == {"text": "All your files", "sensitive": True}
    bridge.install(GIMP)
    until(app, lambda: not bridge.job)
    assert bridge.installed == [GIMP] and bridge.said == [("GIMP is installed.", False)]
    bridge.remove(GIMP)
    until(app, lambda: not bridge.job)
    assert bridge.installed == []


def test_nothing_is_installed_before_permissions_are_shown(app, bridge):
    bridge.install(GIMP)
    bridge.fake.offline = True
    bridge.loadDetails(GIMP)
    until(app, lambda: bridge.details[GIMP]["state"] == "failed")
    bridge.install(GIMP)
    bridge.install("org.unknown.App")
    assert not bridge.job and not bridge.fake.calls
    assert bridge.said and all(problem for _, problem in bridge.said)


def test_queue_progress_and_stop(app, bridge):
    bridge.fake.hold = True
    ready(app, bridge)
    ready(app, bridge, "org.kde.krita")
    bridge.install(GIMP)
    bridge.install("org.kde.krita")
    bridge.install(GIMP)
    until(app, lambda: bridge.job.get("percent") == 40)
    assert bridge.job["id"] == GIMP and bridge.waiting == ["org.kde.krita"]
    bridge.stop("org.kde.krita")
    assert bridge.waiting == []
    bridge.stop(GIMP)
    until(app, lambda: not bridge.job)
    assert bridge.fake.calls == [GIMP] and bridge.installed == [] and bridge.said == [("Stopped.", False)]


def test_updates(app, bridge):
    bridge.fake.apps = {GIMP, "org.kde.Platform"}
    bridge.refresh()
    bridge.checkUpdates()
    until(app, lambda: bridge.checkedUpdates and bridge.installed)
    assert set(bridge.updates) == bridge.fake.apps
    bridge.update("")
    until(app, lambda: not bridge.job)
    assert bridge.updates == {} and bridge.fake.calls == [("update", None)]


def test_limited_internet_is_on_first_and_remembered(app, bridge, tmp_path):
    assert bridge.limited is True
    bridge.start()
    app.processEvents()
    assert not bridge.checkingUpdates
    bridge.limited = False
    assert json.loads((tmp_path / "s.json").read_text()) == {"limitedInternet": False}
    assert bridge._load_limited() is False


def test_every_screen_loads_without_errors(app, bridge):
    problems = []

    def note(kind, context, text):
        problems.append(text)
    old = qInstallMessageHandler(note)
    try:
        bridge.fake.apps = {GIMP}
        engine = window.create(bridge)
        root = engine.rootObjects()[0]
        bridge.start()
        until(app, lambda: bridge.ready)
        from PyQt6.QtQml import QQmlExpression
        for call in ("go('games')", "go('category', 'Tools')", "go('category', 'Graphics')", "find('gimp')", "go('windows')", "go('yours')", f"showApp('{GIMP}')",
                     "askInstall('org.kde.krita')", f"askRemove('{GIMP}')", "askUpdateAll()", "goBack()", "go('explore')"):
            expression = QQmlExpression(engine.rootContext(), root, call)
            expression.evaluate()
            assert not expression.hasError(), expression.error().toString()
            for _ in range(20):
                app.processEvents()
                time.sleep(0.005)
        assert isinstance(root, QObject)
        real = [text for text in problems if "ui/" in text]
        assert real == []
        root.deleteLater()
        app.processEvents()
        engine.deleteLater()
        app.processEvents()
    finally:
        qInstallMessageHandler(old)


# Flathub's whole library

def hit(app_id, **changes):
    return {"app_id": app_id, "name": app_id.split(".")[-1], "summary": "An app", "type": "desktop-application",
            "main_categories": "game", "developer_name": "Someone", "icon": f"https://dl.flathub.org/{app_id}.png",
            "is_free_license": True, "verification_verified": True, "installs_last_month": 5, "arches": ["x86_64"], **changes}


class FakeFlathub:
    """Two pages of games, and a search that finds one chess game."""

    def __init__(self):
        self.asked, self.offline = [], False

    def __call__(self, url, body=None):
        self.asked.append((url, body))
        if self.offline:
            raise OSError("no internet")
        if "/collection/category/game" in url:
            page = 2 if "page=2&" in url else 1
            hits = [hit("org.big.One", installs_last_month=9), hit("com.valvesoftware.Steam")] if page == 1 else [hit("org.small.Two")]
            return json.dumps({"hits": hits, "page": page, "totalPages": 2, "totalHits": 3}).encode()
        if url.endswith("/search"):
            assert json.loads(body)["query"] == "chess"
            return json.dumps({"hits": [hit("org.gnome.Chess")], "page": 1, "totalPages": 1, "totalHits": 1}).encode()
        raise OSError("not found")


@pytest.fixture
def flathub(bridge):
    bridge.online.get = FakeFlathub()
    return bridge.online.get


def loaded(app, bridge, name, state="ready"):
    until(app, lambda: bridge.lists.get(name, {}).get("state") == state)


def test_a_category_loads_page_by_page(app, bridge, flathub):
    bridge.openList("category:Games")
    loaded(app, bridge, "category:Games")
    assert bridge.page("category:Games", 0) == ["org.big.One"]  # Steam is among our picks above
    assert bridge.lists["category:Games"]["more"] and bridge.lists["category:Games"]["total"] == 3
    bridge.moreOf("category:Games")
    loaded(app, bridge, "category:Games")
    assert bridge.page("category:Games", 1) == ["org.small.Two"] and not bridge.lists["category:Games"]["more"]
    asked = len(flathub.asked)
    bridge.moreOf("category:Games")
    bridge.openList("category:Games")
    assert len(flathub.asked) == asked == 2


def test_library_apps_are_labelled_honestly_and_can_be_installed(app, bridge, flathub):
    bridge.openList("search:Chess")
    loaded(app, bridge, "search:Chess")
    chess = bridge.app("org.gnome.Chess")
    assert chess["label"] == "Not tested yet" and chess["untested"] and chess["level"] == 0
    assert chess["trust"] == "Publisher confirmed by Flathub. Open source."
    assert bridge.app("com.valvesoftware.Steam")["label"] == "Should work"
    ready(app, bridge, "org.gnome.Chess")
    bridge.install("org.gnome.Chess")
    until(app, lambda: not bridge.job)
    assert bridge.installed == ["org.gnome.Chess"]


def test_a_category_made_of_several_asks_for_30_apps_in_all(app, bridge, flathub):
    bridge.openList("category:Tools")
    loaded(app, bridge, "category:Tools", "failed")
    assert len(flathub.asked) == 2 and all("per_page=15&" in url for url, _ in flathub.asked)


def test_library_offline_then_again(app, bridge, flathub):
    flathub.offline = True
    bridge.openList("category:Games")
    loaded(app, bridge, "category:Games", "failed")
    assert "internet connection" in bridge.lists["category:Games"]["error"]
    flathub.offline = False
    bridge.moreOf("category:Games")
    loaded(app, bridge, "category:Games")
    # A saved answer is used without internet, also when it is old.
    flathub.offline = True
    saved = library.Library(bridge.online, "x86_64").category("Games", age=0)
    assert [app["id"] for app in saved["apps"]] == ["org.big.One", "com.valvesoftware.Steam"]
    for name in ("category:Nonsense", "search:  ", ""):
        bridge.openList(name)
        assert name not in bridge.lists


def test_apps_from_elsewhere_are_shown_as_installed(app, bridge):
    bridge.fake.apps = {"org.other.Thing", GIMP}
    bridge.refresh()
    until(app, lambda: bridge.ready)
    assert bridge.installed == [GIMP, "org.other.Thing"] and bridge.app("org.other.Thing")["name"] == "Thing"


@pytest.mark.parametrize("bad", [
    {"app_id": "--system"}, {"app_id": "../../etc/passwd"}, {"app_id": "a.b"}, {"app_id": "-x.y.z"}, {"app_id": None},
    {"app_id": "org.x.y\n"}, {"app_id": "org.x/y.z"}, {"name": ""}, {"type": "console-application"}, {"arches": ["aarch64"]}])
def test_unfit_entries_are_dropped(bad):
    assert library.read({**hit("org.good.App"), **bad}, "x86_64") is None


def test_entries_are_cleaned():
    entry = library.read(hit("org.good.App", name="Nice\u202e\n  app", summary="x" * 999, main_categories=["Strange", "audiovideo"],
                             installs_last_month=None, verification_verified="yes", developer_name=None), "x86_64")
    assert entry["name"] == "Nice app" and len(entry["summary"]) == 200 and entry["category"] == "Video and sound"
    assert entry["installs"] == 0 and entry["verified"] is False and entry["developer"] == ""
    assert library.read("text", "x86_64") is None


def test_every_pick_belongs_to_a_shown_category():
    assert {app["category"] for app in catalog.check()[0]} <= set(library.CATEGORIES)


# Windows apps

class FakeWindows:
    def __init__(self):
        self.apps, self.calls = set(), []

    def details(self, app_id):
        return Details([Permission("Internet")], 5_000_000, 140_000_000)

    def installed_apps(self):
        return {app_id: ("Notepad++", "Editor") for app_id in self.apps}

    def updates(self):
        return {app_id: 0 for app_id in self.apps}

    def icon(self, app_id):
        return "/tmp/icon.png" if app_id in self.apps else None

    def choose(self, path):
        if not path.endswith(".exe"):
            raise FlatpakError("This is not a Windows app.")
        return {"id": "windows.file.my-app-12345678", "name": "My App"}

    def install_with_progress(self, app_id, progress, started):
        self.apps.add(app_id)

    def update_with_progress(self, app_id, progress, started):
        self.calls.append(app_id)

    def remove_quietly(self, app_id):
        self.apps.discard(app_id)


NOTEPAD = "windows.notepad-plus-plus"


def test_windows_apps_use_the_same_buttons(app, bridge):
    bridge.windows = FakeWindows()
    seen = []
    bridge.iconReady.connect(lambda app_id, address: seen.append(app_id))
    assert NOTEPAD in bridge.windowsApps and NOTEPAD not in bridge.picks("") and NOTEPAD in bridge.search("notepad")
    assert bridge.app(NOTEPAD)["kind"] == "Windows" and bridge.app(NOTEPAD)["label"] == "Experimental"
    ready(app, bridge, NOTEPAD)
    bridge.install(NOTEPAD)
    until(app, lambda: not bridge.job and seen)
    assert bridge.installed == [NOTEPAD] and seen == [NOTEPAD] and bridge.fake.calls == []
    bridge.checkUpdates()
    until(app, lambda: bridge.checkedUpdates)
    bridge.update("")
    until(app, lambda: not bridge.job and not bridge.waiting)
    assert bridge.windows.calls == [NOTEPAD] and bridge.fake.calls == [("update", None)]
    bridge.remove(NOTEPAD)
    until(app, lambda: not bridge.job)
    assert bridge.installed == [] and bridge.said[-1] == ("Notepad++ is removed.", False)


def test_opening_a_file_asks_first(app, bridge):
    from PyQt6.QtCore import QUrl
    bridge.windows = FakeWindows()
    asked = []
    bridge.fileReady.connect(asked.append)
    bridge.openFile(QUrl.fromLocalFile("/tmp/photo.jpg"))
    until(app, lambda: bridge.said)
    assert "not a Windows app" in bridge.said[0][0] and not asked
    bridge.openFile(QUrl.fromLocalFile("/tmp/my app.exe"))
    until(app, lambda: asked)
    assert bridge.app(asked[0])["name"] == "My App" and bridge.app(asked[0])["kind"] == "Windows"
    assert not bridge.windows.apps  # nothing was installed


def test_the_engine_is_never_shown(app, bridge):
    bridge.fake.apps = {ENGINE, GIMP}
    bridge.refresh()
    until(app, lambda: bridge.ready)
    assert bridge.installed == [GIMP] and bridge.app(ENGINE) == {}
    shown = [path for path in (ROOT / "stack-store/ui").glob("*.qml") if "wine" in path.read_text().lower()]
    assert shown == []


# Flathub

def test_only_flathub_is_contacted():
    assert allowed("https://dl.flathub.org/a.png")
    for url in ("http://dl.flathub.org/a", "https://flathub.org.evil.com/a", "file:///etc/passwd", "https://x@evil.com/", ""):
        assert not allowed(url), url


def test_descriptions_become_plain_text():
    text = plain("<p>Edit  <b>photos</b>.</p>\n<p>It can:</p><ul><li>crop</li><li>draw &amp; paint</li></ul><img src=x>")
    assert text == "Edit photos.\n\nIt can:\n\u2022 crop\n\u2022 draw & paint"


def test_saved_files_and_bad_answers(tmp_path):
    answers = {}

    def get(url, body=None):
        return answers[url] if url in answers else (_ for _ in ()).throw(OSError("offline"))
    online = Online(tmp_path, get)
    assert online.icon(GIMP) is None and online.about(GIMP) is None
    direct = "https://dl.flathub.org/repo/appstream/x86_64/icons/128x128/org.gimp.GIMP.png"
    answers[direct] = b"<html>not a picture</html>"
    assert online.icon(GIMP) is None
    answers["https://flathub.org/api/v2/appstream/org.gimp.GIMP"] = json.dumps({
        "description": "<p>Hi</p>", "icon": "https://dl.flathub.org/media/i.png",
        "screenshots": [{"sizes": [{"width": "1920", "src": "https://dl.flathub.org/big.png"},
                                   {"width": "624", "src": "https://dl.flathub.org/small.png"}]},
                        {"sizes": [{"width": "624", "src": "https://evil.example/x.png"}]}]}).encode()
    answers["https://dl.flathub.org/media/i.png"] = answers["https://dl.flathub.org/small.png"] = b"\x89PNG data"
    assert online.icon(GIMP).read_bytes() == b"\x89PNG data"
    assert [path.name for path in online.pictures(GIMP)] == ["org.gimp.GIMP-0.png"]
    answers.clear()
    assert online.icon(GIMP) and online.about(GIMP)["text"] == "Hi"  # still there offline
