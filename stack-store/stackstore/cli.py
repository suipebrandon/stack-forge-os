"""The stack-store command."""
import argparse
import pathlib
import platform
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent.parent / "runtime-manager"))
from flatpak.backend import Flatpak, FlatpakError  # noqa: E402
from flatpak.permissions import not_requested  # noqa: E402
from resolver import select_runtime  # noqa: E402

from . import catalog  # noqa: E402

LABELS = {
    "verified": "Works, tested",
    "supported": "Should work",
    "community-tested": "May work",
    "experimental": "Experimental",
    "unsupported": "Not supported here",
}
TYPES = {"linux-app": "Linux", "windows-app": "Windows", "windows-game": "Game", "android-app": "Android", "web-app": "Web"}


class Store:
    def __init__(self, backend=None, apps=None, errors=(), arch=None, ask=input):
        if apps is None:
            apps, errors = catalog.check()
        self.apps, self.errors = apps, errors
        self.flatpak = backend or Flatpak()
        self.arch = arch or platform.machine()
        self.ask = ask

    def label(self, app):
        return select_runtime(app, self.arch)["label"]

    def confirm(self, question, yes):
        if yes:
            return True
        try:
            return self.ask(f"{question} [y/N] ").strip().lower() in ("y", "yes")
        except EOFError:
            return False

    def supported(self, app):
        """Raise if this app cannot be installed on this computer yet."""
        choice = select_runtime(app, self.arch)
        if choice["label"] == "unsupported":
            raise catalog.CatalogError(f"{app['name']} is not supported here. {choice.get('reason', '')}".strip())
        if choice["runtime"] == "wine":
            raise catalog.CatalogError(f"{app['name']} is a Windows app. Install and open it in the Stack Store window.")
        if choice["runtime"] != "flatpak":
            raise catalog.CatalogError(f"{TYPES[app['type']]} apps are not available yet. They come in a later stage.")
        return app["sources"]["flatpakRef"]

    def print_permissions(self, app, permissions):
        print(f"\nWhat {app['name']} can use")
        for permission in permissions:
            print(f"  {'!' if permission.sensitive else '-'} {permission.text}")
        if not permissions:
            print("  - Nothing beyond its own window")
        missing = not_requested(permissions)
        if missing:
            print("Does not ask for: " + ", ".join(missing))
        if any(permission.sensitive for permission in permissions):
            print("Lines marked ! are sensitive. Continue only if you trust this app.")

    # Commands

    def list(self, args):
        apps = catalog.search(self.apps, " ".join(args.words)) if args.words else self.apps
        try:
            installed = self.flatpak.installed()
        except FlatpakError:
            installed = set()
        if args.installed:
            apps = [app for app in apps if app["sources"].get("flatpakRef") in installed]
        if not apps:
            print("No apps found.")
            return 0
        width = max(len(app["name"]) for app in apps)
        for app in apps:
            mark = "installed" if app["sources"].get("flatpakRef") in installed else ""
            print(f"{app['name']:<{width}}  {TYPES[app['type']]:<8} {LABELS[self.label(app)]:<19} "
                  f"{mark:<10} {app.get('summary', '')}".rstrip())
        return 0

    def info(self, args):
        app = catalog.find(self.apps, args.app)
        print(f"{app['name']}: {app.get('summary', '')}")
        print(f"  Type:     {TYPES[app['type']]}")
        print(f"  Status:   {LABELS[self.label(app)]}")
        print(f"  Made by:  {app.get('developer', 'unknown')}")
        print(f"  From:     {app['sources']['origin']} ({app['id']})")
        self.print_permissions(app, self.flatpak.permissions(self.supported(app)))
        return 0

    def install(self, args):
        app = catalog.find(self.apps, args.app)
        ref = self.supported(app)
        if ref in self.flatpak.installed():
            print(f"{app['name']} is already installed.")
            return 0
        # Never install without being able to show what the app can use.
        self.print_permissions(app, self.flatpak.permissions(ref))
        if self.label(app) == "experimental":
            print("\nThis app is experimental: expect problems and keep copies of your work.")
        print()
        if not self.confirm(f"Install {app['name']}?", args.yes):
            print("Nothing was installed.")
            return 1
        self.flatpak.install(ref)
        print(f"\n{app['name']} is installed. Open it from your app menu, or run: stack-store open \"{app['name']}\"")
        return 0

    def remove(self, args):
        app = catalog.find(self.apps, args.app)
        ref = app["sources"].get("flatpakRef")
        if ref not in self.flatpak.installed():
            print(f"{app['name']} is not installed.")
            return 0
        if args.delete_data:
            print(f"This also deletes everything {app['name']} saved in its own folder. This cannot be undone.")
        if not self.confirm(f"Remove {app['name']}?", args.yes):
            print("Nothing was removed.")
            return 1
        self.flatpak.remove(ref, args.delete_data)
        print(f"{app['name']} is removed." + ("" if args.delete_data else " Its settings were kept."))
        print("To free space from shared parts that nothing uses any more, run: flatpak uninstall --unused")
        return 0

    def open(self, args):
        app = catalog.find(self.apps, args.app)
        ref = self.supported(app)
        if ref not in self.flatpak.installed():
            raise catalog.CatalogError(f"{app['name']} is not installed. Run: stack-store install \"{app['name']}\"")
        self.flatpak.open(ref)
        return 0

    def check(self, args):
        failures = list(self.errors)
        for app in self.apps if args.online else ():
            ref = app["sources"].get("flatpakRef")
            if not ref:
                continue
            try:
                self.flatpak.exists(ref)
                print(f"OK    {app['name']}")
            except FlatpakError as error:
                failures.append(f"{app['name']} ({ref}): {error}")
        for failure in failures:
            print(f"FAIL  {failure}")
        where = " here and on Flathub" if args.online else ""
        print(f"Checked {len(self.apps)} app descriptions{where}. Problems: {len(failures)}.")
        return 1 if failures else 0


def parser():
    main = argparse.ArgumentParser(prog="stack-store", description="Find, install and remove apps on Stack Forge OS.")
    commands = main.add_subparsers(dest="command", required=True, metavar="command")

    def add(name, help_text, app=False, yes=False):
        command = commands.add_parser(name, help=help_text, description=help_text)
        if app:
            command.add_argument("app", help="app name, such as GIMP")
        if yes:
            command.add_argument("-y", "--yes", action="store_true", help="do not ask for confirmation")
        return command

    listing = add("list", "Show the apps in the store")
    listing.add_argument("words", nargs="*", help="only apps matching these words")
    listing.add_argument("--installed", action="store_true", help="only installed apps")
    add("info", "Show an app and what it can use", app=True)
    add("install", "Install an app after showing what it can use", app=True, yes=True)
    add("remove", "Remove an app", app=True, yes=True).add_argument(
        "--delete-data", action="store_true", help="also delete the app's own settings and files")
    add("open", "Open an installed app", app=True)
    add("check", "Check the app descriptions").add_argument(
        "--online", action="store_true", help="also check that Flathub has each app")
    return main


def main(argv=None, store=None):
    args = parser().parse_args(argv)
    try:
        store = store or Store()
        return getattr(store, args.command)(args)
    except (catalog.CatalogError, FlatpakError) as error:
        print(f"stack-store: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 130
