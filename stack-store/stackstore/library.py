"""The whole Flathub library, read the way Ubuntu's App Center reads its store:
one category or search at a time, with the answers kept on this computer.

Flathub decides what is in it. The apps in stack-store/apps are our own picks,
and stay the only ones that say "Should work" or "Works, tested".
"""
import hashlib
import json
import platform
import re
import urllib.parse

from .catalog import CatalogError

API = "https://flathub.org/api/v2"
PAGE = 30  # about 50 kB of text, before compression
DAY = 24 * 3600
OFFLINE = "Flathub could not be reached. Check your internet connection and try again."
# Our categories, and the Flathub categories inside each.
CATEGORIES = {
    "Internet": ["network"],
    "Office": ["office"],
    "Graphics": ["graphics"],
    "Video and sound": ["audiovideo"],
    "Games": ["game"],
    "Education": ["education", "science"],
    "Development": ["development"],
    "Tools": ["utility", "system"],
}
OURS = {theirs: ours for ours, group in CATEGORIES.items() for theirs in group}
# App names become file names and Flatpak arguments, so nothing else may pass.
APP_ID = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*(\.[A-Za-z0-9_-]+){2,}")


def _line(value, longest):
    """One clean line of text from the internet."""
    text = " ".join(str(value or "").split())
    return "".join(char for char in text if char.isprintable())[:longest]


def read(hit, arch):
    """Keep what we show from one Flathub entry, or None if it does not fit here."""
    if not isinstance(hit, dict) or hit.get("type") in ("console-application", "runtime"):
        return None
    app_id, name = str(hit.get("app_id") or ""), _line(hit.get("name"), 80)
    if len(app_id) > 255 or not APP_ID.fullmatch(app_id) or not name:
        return None
    if hit.get("arches") and arch not in hit["arches"]:
        return None
    groups = hit.get("main_categories") or []
    groups = [groups] if isinstance(groups, str) else groups
    category = next((OURS[str(group).lower()] for group in groups if str(group).lower() in OURS), "")
    installs = hit.get("installs_last_month")
    return {"id": app_id, "name": name, "summary": _line(hit.get("summary"), 200), "category": category,
            "developer": _line(hit.get("developer_name"), 80), "icon": str(hit.get("icon") or ""),
            "verified": hit.get("verification_verified") is True, "free": hit.get("is_free_license") is True,
            "installs": installs if isinstance(installs, int) else 0}


class Library:
    def __init__(self, online, arch=None):
        self.online = online
        self.arch = arch or platform.machine()

    def _ask(self, file, age, url, body=None):
        """One answer from Flathub, or the saved copy: {apps, more, total}."""
        def fetch():
            answer = json.loads(self.online.get(url, body) if body else self.online.get(url))
            if not isinstance(answer, dict) or not isinstance(answer.get("hits"), list):
                raise ValueError("not a list of apps")
            apps = [app for app in (read(hit, self.arch) for hit in answer["hits"]) if app]
            return json.dumps({"apps": apps, "more": int(answer.get("page") or 1) < int(answer.get("totalPages") or 1),
                               "total": int(answer.get("totalHits") or len(apps))}).encode()
        path = self.online.keep(file, fetch, age)
        try:
            return json.loads(path.read_text(encoding="utf-8")) if path else None
        except ValueError:
            path.unlink(missing_ok=True)
            return None

    def category(self, name, page=1, age=DAY):
        """One page of a category, most installed first."""
        answers = []
        for group in CATEGORIES[name]:
            query = urllib.parse.urlencode({"page": page, "per_page": PAGE // len(CATEGORIES[name]), "sort_by": "installs_last_month"})
            answers.append(self._ask(f"library/{group}-{page}.json", age, f"{API}/collection/category/{group}?{query}"))
        return self._join(answers)

    def search(self, words, page=1, age=DAY):
        words = " ".join(words.lower().split())
        body = json.dumps({"query": words, "page": page, "hits_per_page": PAGE, "filters": [
            {"filterType": "type", "value": "desktop-application"}, {"filterType": "arches", "value": self.arch}]})
        file = hashlib.sha256(words.encode()).hexdigest()[:24]
        return self._join([self._ask(f"search/{file}-{page}.json", age, f"{API}/search", body.encode())], sort=False)

    @staticmethod
    def _join(answers, sort=True):
        answers = [answer for answer in answers if answer]
        if not answers:
            raise CatalogError(OFFLINE)
        apps = list({app["id"]: app for answer in answers for app in answer["apps"]}.values())
        if sort:
            apps.sort(key=lambda app: -app["installs"])
        return {"apps": apps, "more": any(answer["more"] for answer in answers),
                "total": sum(answer["total"] for answer in answers)}
