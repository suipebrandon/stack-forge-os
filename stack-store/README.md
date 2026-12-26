# Stack Store

Find, install and remove apps. Runs on Stack Forge OS and on Ubuntu, so it can be developed without building the OS.

## Set up on Ubuntu (once)

```bash
sudo apt install -y flatpak python3-jsonschema
flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
chmod +x stack-store/stack-store
mkdir -p ~/.local/bin && ln -sf "$PWD/stack-store/stack-store" ~/.local/bin/stack-store
```

Run these from the project folder. If `stack-store` is not found afterwards, log out and back in.

## The window

```bash
sudo apt install -y --no-install-recommends python3-pyqt6 python3-pyqt6.qtquick python3-pyqt6.qtqml \
  qml6-module-qtquick qml6-module-qtquick-controls qml6-module-qtquick-templates qml6-module-qtquick-layouts \
  qml6-module-qtquick-shapes qml6-module-qtquick-window qml6-module-qtqml-workerscript qt6-svg-plugins
python3 stack-store/stack-store-window
```

The packages are about 100 MB if you have no Qt 6 apps yet. Stack Forge OS already includes them.

## Where apps come from

Like Ubuntu's App Center, the Store has no apps inside it. It shows a library that others fill:

- **Flathub, everything**: categories and search ask Flathub, 30 apps at a time, most installed first. Answers are kept for a day, or a week with "Limited internet" on. These apps say "Not tested yet".
- **Our picks**: the files in `apps/`. They come first, and are the only ones that say "Should work" or "Works, tested".

A Windows library and a separate game library come later, one at a time. The commands below know only our picks.

## Commands

| Command | What it does |
|---|---|
| `stack-store list` | Every app and how well it should work |
| `stack-store list video` | Only apps matching a word |
| `stack-store list --installed` | Only installed apps |
| `stack-store info gimp` | Details, and what the app can use |
| `stack-store install gimp` | Shows what it can use, asks, then installs |
| `stack-store open gimp` | Opens it |
| `stack-store remove gimp` | Removes it and keeps its settings |
| `stack-store check --online` | Checks our files, and that Flathub has every app |

## Add an app

Copy a file in `apps/`, name it after the Flathub id, and change its contents. Then run `stack-store check --online`.

Use `"compatibility": "supported"` until someone has installed, opened and removed the app on Stack Forge OS. Only then change it to `"verified"`.

## How it fits together

- `apps/`: our own picks, one description per app
- `stackstore/library.py`: everything else on Flathub, by category or search
- `app-schema.json`: the rules every description must follow
- `collections.json`: which apps appear in the groups on Explore, Games and Windows apps
- `alternatives.json`: Linux apps that replace a Windows app
- `stackstore/cli.py`: the commands
- `stackstore/window.py`: gives the window its data and runs installs in the background
- `stackstore/online.py`: icons, descriptions and pictures from Flathub
- `ui/`: the screens (Qt Quick), fonts (Barlow, SIL Open Font License) and artwork
- `../runtime-manager/resolver.py`: decides which runtime an app needs
- `../runtime-manager/flatpak/`: runs Flatpak and explains permissions
