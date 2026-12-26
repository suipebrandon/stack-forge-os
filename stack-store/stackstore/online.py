"""Icons, descriptions and pictures from Flathub, kept on this computer.

Everything here is optional: without internet the Store shows letters and our
own short summaries instead.
"""
import html.parser
import http.client
import json
import os
import pathlib
import re
import time
import urllib.parse
import urllib.request
import zlib

HOSTS = {"flathub.org", "dl.flathub.org"}
ICON = "https://dl.flathub.org/repo/appstream/x86_64/icons/128x128/{}.png"
ABOUT = "https://flathub.org/api/v2/appstream/{}"
MONTH = 30 * 24 * 3600
LIMIT = 6_000_000


def default_folder():
    base = os.environ.get("XDG_CACHE_HOME") or pathlib.Path.home() / ".cache"
    return pathlib.Path(base) / "stackforge" / "store"


def allowed(url):
    parts = urllib.parse.urlsplit(url)
    return parts.scheme == "https" and parts.hostname in HOSTS


def download(url, body=None):
    """Read from Flathub only, also after a redirect. A body makes it a question (POST)."""
    if not allowed(url):
        raise OSError(f"refused address: {url}")
    request = urllib.request.Request(url, data=body, headers={
        "User-Agent": "stack-store", "Accept-Encoding": "gzip", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            if not allowed(response.geturl()):
                raise OSError(f"refused address: {response.geturl()}")
            data = response.read(LIMIT + 1)
            if response.headers.get("Content-Encoding") == "gzip":
                data = zlib.decompressobj(wbits=31).decompress(data, LIMIT + 1)
    except (http.client.HTTPException, zlib.error) as error:
        raise OSError(f"broken answer: {error!r}") from None
    if len(data) > LIMIT:
        raise OSError("file too large")
    return data


class _Text(html.parser.HTMLParser):
    """Flathub descriptions use a few HTML tags. Keep only their text."""

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.parts.append("\n\n")
        elif tag == "li":
            self.parts.append("\n\u2022 ")

    def handle_data(self, data):
        self.parts.append(" ".join(data.split()) + (" " if data[-1:].isspace() else "") if data.strip() else "")


def plain(text):
    parser = _Text()
    parser.feed(text)
    parser.close()
    return re.sub(r"\n{3,}", "\n\n", re.sub(r" *\n *", "\n", "".join(parser.parts))).strip()


class Online:
    def __init__(self, folder=None, get=download):
        self.folder = pathlib.Path(folder or default_folder())
        self.get = get

    def keep(self, name, fetch, age=MONTH):
        """Return the saved file, fetching it when missing or older than age."""
        path = self.folder / name
        try:
            fresh = time.time() - path.stat().st_mtime < age
        except OSError:
            fresh = False
        if not fresh:
            try:
                data = fetch()
                path.parent.mkdir(parents=True, exist_ok=True)
                part = path.with_suffix(".part")
                part.write_bytes(data)
                part.replace(path)
            except (OSError, ValueError):
                pass  # an old copy is better than nothing
        return path if path.is_file() else None

    def _image(self, url):
        data = self.get(url)
        if not data.startswith((b"\x89PNG", b"\xff\xd8", b"RIFF")):
            raise ValueError("not a picture")
        return data

    def _about(self, app_id):
        data = json.loads(self.get(ABOUT.format(app_id)))
        pictures = []
        for shot in data.get("screenshots") or []:
            sizes = [size for size in shot.get("sizes") or [] if allowed(size.get("src", ""))]
            if sizes:  # the one closest to 624 pixels wide is sharp enough and small
                pictures.append(min(sizes, key=lambda size: abs(int(size.get("width") or 0) - 624))["src"])
        icon = data.get("icon") or ""
        return json.dumps({"text": plain(data.get("description") or ""), "pictures": pictures[:3],
                           "icon": icon if allowed(icon) else ""}).encode()

    def about(self, app_id):
        path = self.keep(f"about/{app_id}.json", lambda: self._about(app_id))
        try:
            return json.loads(path.read_text(encoding="utf-8")) if path else None
        except ValueError:
            path.unlink()
            return None

    def icon(self, app_id, address=""):
        def fetch():
            try:
                return self._image(address if allowed(address) else ICON.format(app_id))
            except (OSError, ValueError):
                url = (self.about(app_id) or {}).get("icon")
                if not url:
                    raise
                return self._image(url)
        return self.keep(f"icons/{app_id}.png", fetch)

    def pictures(self, app_id):
        urls = (self.about(app_id) or {}).get("pictures", [])
        found = [self.keep(f"pictures/{app_id}-{number}.png", lambda url=url: self._image(url))
                 for number, url in enumerate(urls)]
        return [path for path in found if path]
