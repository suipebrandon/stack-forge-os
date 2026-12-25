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
from stackstore import catalog, cli, window
from stackstore.online import Online, allowed, plain

GIMP = "org.gimp.GIMP"


class FakeFlatpak:
    def __init__(self):
        self.apps, self.calls, self.offline, self.hold, self.stopped = set(), [], False, False, False

    def installed(self):
        return set(self.apps)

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
    def offline(url):
        raise OSError("no internet")
    flatpak = FakeFlatpak()
    made = window.Bridge(cli.Store(flatpak, arch="x86_64"), Online(tmp_path / "cache", offline), tmp_path / "s.json")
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
        for call in ("go('games')", "go('category', 'Graphics')", "find('gimp')", "go('windows')", "go('yours')", f"showApp('{GIMP}')",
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

    def get(url):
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
