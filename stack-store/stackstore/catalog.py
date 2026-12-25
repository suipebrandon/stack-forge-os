"""Load and check the app descriptions in stack-store/apps."""
import json
import pathlib

from jsonschema import Draft7Validator

ROOT = pathlib.Path(__file__).resolve().parent.parent
APPS = ROOT / "apps"
VALIDATOR = Draft7Validator(json.loads((ROOT / "app-schema.json").read_text(encoding="utf-8")))


class CatalogError(Exception):
    pass


def problems(app):
    """Plain list of what is wrong with one app description."""
    return [f"{'.'.join(map(str, error.absolute_path)) or 'app'}: {error.message}"
            for error in VALIDATOR.iter_errors(app)]


def check(folder=APPS):
    """Return (apps, errors). A broken file never stops the others."""
    apps, errors, seen = [], [], {}
    for path in sorted(pathlib.Path(folder).glob("*.json")):
        try:
            app = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            errors.append(f"{path.name}: not valid JSON ({error})")
            continue
        found = problems(app)
        if not found and path.stem != app["id"]:
            found = [f"the file should be named {app['id']}.json"]
        if not found and app["id"].lower() in seen:
            found = [f"same id as {seen[app['id'].lower()]}"]
        if found:
            errors += [f"{path.name}: {problem}" for problem in found]
        else:
            seen[app["id"].lower()] = path.name
            apps.append(app)
    return sorted(apps, key=lambda app: app["name"].lower()), errors


def search(apps, words):
    wanted = words.lower().split()
    return [app for app in apps
            if all(word in " ".join((app["name"], app.get("summary", ""), app.get("category", ""), app["id"])).lower()
                   for word in wanted)]


def find(apps, name):
    """Find one app by id, exact name, or a unique part of its name."""
    key = name.lower()
    for app in apps:
        if key in (app["id"].lower(), app["name"].lower()):
            return app
    matches = [app for app in apps if key in app["name"].lower()] or search(apps, name)
    if len(matches) == 1:
        return matches[0]
    if matches:
        raise CatalogError(f"'{name}' matches several apps: " + ", ".join(app["name"] for app in matches))
    raise CatalogError(f"'{name}' is not in the store. Run 'stack-store list' to see every app.")
