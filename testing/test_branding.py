"""Check that the branding files are complete and refer to each other correctly."""
import configparser
import json
import pathlib
import re

BASE = pathlib.Path(__file__).resolve().parent.parent / "os" / "base-image"
FILES = BASE / "files"
SHARE = FILES / "usr" / "share"
BOOT = SHARE / "plymouth" / "themes" / "stackforge"
THEME = SHARE / "plasma" / "look-and-feel" / "org.stackforge.desktop"


def read(path):
    return path.read_text(encoding="utf-8")


def test_startup_animation_has_all_its_pictures():
    names = set(re.findall(r'load\("([^"]+)"\)', read(BOOT / "stackforge.script")))
    assert len(names) == 8
    for name in names:
        assert (BOOT / name).read_bytes().startswith(b"\x89PNG"), name


def test_startup_animation_is_selected():
    assert "Theme=stackforge" in read(FILES / "etc/plymouth/plymouthd.conf")
    assert "ModuleName=script" in read(BOOT / "stackforge.plymouth")
    assert '"rhgb"' in read(FILES / "usr/lib/bootc/kargs.d/10-stackforge-splash.toml")


def test_wallpaper_is_used_by_login_and_desktop():
    images = SHARE / "wallpapers/StackForge/contents/images"
    for size in ("1920x1080", "1920x1200", "3840x2160"):
        assert (images / f"{size}.jpg").read_bytes().startswith(b"\xff\xd8"), size
    assert json.loads(read(SHARE / "wallpapers/StackForge/metadata.json"))["KPlugin"]["Id"] == "StackForge"
    assert "Image=file:///usr/share/wallpapers/StackForge" in read(FILES / "etc/plasmalogin.conf")
    assert "Image=StackForge" in read(THEME / "contents/defaults")


def test_theme_package_and_colours():
    assert json.loads(read(THEME / "metadata.json"))["KPlugin"]["Id"] == THEME.name
    assert "ColorScheme=StackForge" in read(THEME / "contents/defaults")
    colours = configparser.ConfigParser(strict=True, interpolation=None)
    colours.optionxform = str
    colours.read_string(read(SHARE / "color-schemes/StackForge.colors"))
    assert colours["General"]["ColorScheme"] == "StackForge"
    for section in ("Window", "View", "Button", "Selection", "Tooltip"):
        assert "BackgroundNormal" in colours[f"Colors:{section}"]


def test_menu_icon_exists():
    name = re.search(r'writeConfig\("icon", "([^"]+)"\)', read(THEME / "contents/layouts/org.kde.plasma.desktop-layout.js")).group(1)
    assert (SHARE / "icons/hicolor/scalable/apps" / f"{name}.svg").exists()
    assert f'set_os LOGO "{name}"' in read(BASE / "branding.sh")


def test_build_installs_branding_and_keeps_fedora_id():
    container = read(BASE / "Containerfile")
    assert "plymouth-plugin-script" in container
    assert container.index("branding.sh") < container.index("bootc container lint")
    script = read(BASE / "branding.sh")
    assert "set -euo pipefail" in script and "|| true" not in script
    assert "set_os ID " not in script and "set_os VERSION_ID" not in script


def test_fedora_logo_is_replaced_everywhere():
    script = read(BASE / "branding.sh")
    for name in ("start-here*", "fedora-logo*", "distributor-logo*"):
        assert name in script


def test_lock_screen_uses_our_wallpaper():
    settings = configparser.ConfigParser(strict=True, interpolation=None)
    settings.optionxform = str
    settings.read_string(read(BASE / "kscreenlockerrc"))
    assert settings["Greeter"]["WallpaperPlugin"] == "org.kde.image"
    picture = settings["Greeter][Wallpaper][org.kde.image][General"]["Image"]
    assert (FILES / picture.removeprefix("file:///") / "metadata.json").exists()
    assert "kscreenlockerrc /etc/xdg/kscreenlockerrc" in read(BASE / "Containerfile")


def test_every_vm_update_gets_a_new_name():
    script = read(BASE / "vm-update.sh")
    assert re.search(r'^FILE="/var/tmp/stackforge-\$\(date [^)]+\)\.tar"$', script, re.M)


def test_store_is_part_of_the_image():
    container, entry = read(BASE / "Containerfile"), read(SHARE / "applications/org.stackforge.Store.desktop")
    for part in ("stack-store /usr/lib/stackforge/stack-store", "runtime-manager /usr/lib/stackforge/runtime-manager"):
        assert f"COPY --from=project {part}" in container
    for script in ("build.sh", "share-with-vm.sh"):
        assert "--build-context project=../.." in read(BASE / script)
    command = re.search(r"^Exec=(\S+)$", entry, re.M).group(1)
    assert f"/usr/bin/{command} " in container
    icon = re.search(r"^Icon=(\S+)$", entry, re.M).group(1)
    assert (SHARE / "icons/hicolor/scalable/apps" / f"{icon}.svg").exists()
    assert "org.stackforge.Store.desktop" in read(THEME / "contents/layouts/org.kde.plasma.desktop-layout.js")
