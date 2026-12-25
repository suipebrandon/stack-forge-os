"""Turn Flatpak's technical permissions into plain words.

Input is the text of "flatpak remote-info --show-metadata". Anything this
file does not recognise is still shown, never hidden.
"""
import configparser
from dataclasses import dataclass

FOLDERS = {
    "xdg-desktop": "Desktop folder", "xdg-documents": "Documents folder",
    "xdg-download": "Downloads folder", "xdg-music": "Music folder",
    "xdg-pictures": "Pictures folder", "xdg-videos": "Videos folder",
    "xdg-public-share": "Public folder", "xdg-templates": "Templates folder",
}
ALL_FILES = {"host": "All your files", "home": "All files in your home folder"}
SYSTEM_FILES = {
    "host-os": "System programs", "host-etc": "System settings files",
    "host-root": "The whole system disk", "/": "The whole system disk",
}
SOCKETS = {
    "pulseaudio": ("Sound and microphone", False),
    "cups": ("Printers", False),
    "pcsc": ("Smart cards", False),
    "ssh-auth": ("Your SSH keys", True),
    "gpg-agent": ("Your encryption keys", True),
    "session-bus": ("Full control of your other apps", True),
    "system-bus": ("Full access to system services", True),
}
DEVICES = {
    "all": ("Cameras, controllers and all other devices", True),
    "input": ("Game controllers and input devices", False),
    "usb": ("USB devices", True),
    "kvm": ("Virtual machines", False),
}
SERVICES = {
    "org.freedesktop.Flatpak": ("Run commands outside its sandbox", True),
    "org.freedesktop.secrets": ("Saved passwords service", True),
    "org.kde.kwalletd5": ("Saved passwords service", True),
    "org.kde.kwalletd6": ("Saved passwords service", True),
}
# Normal for any app with a window, so not worth a line of their own.
ROUTINE = {"ipc", "wayland", "fallback-x11", "dri", "shm"}
# Shown under "does not ask for" when absent.
NOTABLE = ("Internet", "All your files", "Sound and microphone", "Cameras, controllers and all other devices")


@dataclass(frozen=True)
class Permission:
    text: str
    sensitive: bool = False


def _split(value):
    return [item for item in value.split(";") if item]


def _file_permission(item):
    path, _, mode = item.partition(":")
    note = ", read only" if mode == "ro" else ""
    if path in ALL_FILES:
        return Permission(ALL_FILES[path] + note, True)
    if path in SYSTEM_FILES:
        return Permission(SYSTEM_FILES[path] + note, True)
    base, _, rest = path.partition("/")
    if base in FOLDERS:
        return Permission(FOLDERS[base] + (f" ({rest})" if rest else "") + note)
    if base == "xdg-run":
        return None  # connections to desktop services, not files
    if base in ("xdg-config", "xdg-data", "xdg-cache"):
        return Permission(f"Settings of {rest}{note}") if rest else Permission(f"Settings of all your apps{note}", True)
    if path == "/tmp":
        return Permission("Temporary files" + note)
    # Hidden folders can hold keys and passwords, for example ~/.ssh.
    return Permission(f"Folder {path}{note}", path.startswith(("/", "~/.")))


def describe(text):
    """Return a list of Permission, the sensitive ones first."""
    parser = configparser.ConfigParser(delimiters=("=",), strict=False, interpolation=None)
    parser.optionxform = str
    parser.read_string(text)
    context = parser["Context"] if parser.has_section("Context") else {}
    found = []

    shared = _split(context.get("shared", ""))
    if any(item == "network" or item.startswith("if:network:") for item in shared):
        found.append(Permission("Internet"))
    found += [Permission(f"Shared resource: {item}", True) for item in shared
              if item not in ROUTINE and "network" not in item]

    sockets = _split(context.get("sockets", ""))
    conditional = {item.split(":")[1] for item in sockets if item.startswith("if:")}
    names = [item for item in sockets if not item.startswith("if:")]
    for name in dict.fromkeys(names + sorted(conditional)):
        if name in SOCKETS:
            found.append(Permission(*SOCKETS[name]))
        elif name == "x11":
            if "wayland" not in names and "x11" not in conditional:
                found.append(Permission("Older display system: can watch other older apps", True))
        elif name not in ROUTINE:
            found.append(Permission(f"Connection: {name}", True))

    for item in _split(context.get("devices", "")):
        name = item.split(":")[1] if item.startswith("if:") else item
        if name in DEVICES:
            found.append(Permission(*DEVICES[name]))
        elif name not in ROUTINE:
            found.append(Permission(f"Device: {name}", True))

    files = [item for item in _split(context.get("filesystems", "")) if not item.startswith("!")]
    if {"host", "home", "host:rw", "home:rw"} & set(files):
        # Folders inside "all your files" add nothing new.
        files = [item for item in files if item.partition("/")[0].partition(":")[0] not in
                 {*FOLDERS, "xdg-config", "xdg-data", "xdg-cache", "~"}]
    for item in files:
        if item:
            permission = _file_permission(item)
            if permission:
                found.append(permission)

    for item in _split(context.get("features", "")):
        if item == "bluetooth":
            found.append(Permission("Bluetooth"))
        elif item == "devel":
            found.append(Permission("Developer tools: can inspect its own processes"))

    other_services = 0
    for section in ("Session Bus Policy", "System Bus Policy"):
        for name, access in (parser[section].items() if parser.has_section(section) else ()):
            if access not in ("talk", "own"):
                continue
            if name in SERVICES:
                found.append(Permission(*SERVICES[name]))
            else:
                other_services += 1
    if other_services:
        found.append(Permission(f"{other_services} desktop service{'s' if other_services > 1 else ''}, such as notifications"))

    unique = list(dict.fromkeys(found))
    return sorted(unique, key=lambda permission: not permission.sensitive)


def not_requested(permissions):
    """Notable things this app does not ask for."""
    texts = " | ".join(permission.text for permission in permissions)
    missing = [name for name in NOTABLE if name not in texts]
    if "All files in your home folder" in texts and "All your files" in missing:
        missing.remove("All your files")
    return missing
